import { UA, WebSocketInterface } from "jssip/lib/JsSIP";
import { RTCSessionEvent, CallOptions } from "jssip/lib/UA";
import { EndEvent, PeerConnectionEvent, IncomingEvent, IceCandidateEvent, RTCSession } from "jssip/lib/RTCSession";
import pjson from "../package.json";

const version = pjson.version;

console.info(
    `%c SIP-CORE %c ${version} `,
    "color: white; background: dodgerblue; font-weight: 700;",
    "color: dodgerblue; background: white; font-weight: 700;",
);

/** Enum representing the various states of a SIP call */
export enum CALLSTATE {
    IDLE = "idle",
    INCOMING = "incoming",
    OUTGOING = "outgoing",
    CONNECTING = "connecting",
    CONNECTED = "connected",
}

/** Enum representing the kind of audio device */
export enum AUDIO_DEVICE_KIND {
    INPUT = "audioinput",
    OUTPUT = "audiooutput",
}

/** Mapping of a Home Assistant username to a SIP user */
export interface User {
    ha_username: string;
    display_name: string;
    extension: string;
    password: string;
}

export interface ICEConfig extends RTCConfiguration {
    /** Timeout in milliseconds for ICE gathering */
    iceGatheringTimeout?: number;
}

/** Configuration for SIP Core */
export interface SIPCoreConfig {
    door_extensions?: string[];
    ice_config: ICEConfig;
    backup_user: User;
    users: User[];
    /** URL for incoming call ringtone */
    incomingRingtoneUrl: string;
    /** URL for outgoing call ringtone */
    outgoingRingtoneUrl: string;
    /** Output configuration */
    out: String;
    auto_answer: boolean;
    popup_config: Object | null;
    popup_override_component: string | null;
    /**
     * Whether to use video in SIP calls.
     * @experimental
     */
    sip_video: boolean;
    pbx_server: string;
    /**
     * Custom WebSocket URL to use when ingress is not setup
     *
     * @example
     * "wss://sip.example.com/ws"
     */
    custom_wss_url: string;
}

/**
 * Main class for SIP Core functionality.
 * Handles SIP registration, call management, and audio device management.
 */
export class SIPCore {
    /**
     * The JSSIP User Agent instance
     * @see {@link https://jssip.net/documentation/3.1.x/api/ua/}
     */
    public ua!: UA;

    /**
     * The current RTC session, if available
     * @see {@link https://jssip.net/documentation/3.1.x/api/session/}
     */
    public RTCSession: RTCSession | null = null;

    public version: string = version;
    public hass: any;
    public user!: User;
    public config!: SIPCoreConfig;

    private heartBeatHandle: ReturnType<typeof setInterval> | null = null;
    private heartBeatIntervalMs: number = 30000;

    public mediaStatus = { state: "idle", tx: 0, rx: 0, mic: false, muted: false, error: "" };
    public playbackBlocked = false;
    public callNotice = "";
    private mediaTimer: ReturnType<typeof setInterval> | null = null;
    private mediaSince = 0;
    private mediaLastTx = 0;
    private mediaLastRx = 0;
    private mediaPolling = false;

    private resetMedia(): void {
        if (this.mediaTimer !== null) clearInterval(this.mediaTimer);
        this.mediaTimer = null;
        this.mediaStatus = { state: "idle", tx: 0, rx: 0, mic: false, muted: false, error: "" };
    }

    private monitorMedia(): void {
        this.resetMedia();
        this.mediaSince = Date.now(); this.mediaLastTx = 0; this.mediaLastRx = 0;
        this.mediaStatus.state = this.playbackBlocked ? "failed" : "connecting";
        if (this.playbackBlocked) this.mediaStatus.error = "Tonwiedergabe blockiert. Bitte Ton einschalten.";
        this.mediaTimer = setInterval(() => void this.sampleMedia(), 1000);
    }

    private async sampleMedia(): Promise<void> {
        const session = this.RTCSession, pc = session?.connection;
        if (!pc || this.mediaPolling) return;
        this.mediaPolling = true;
        try {
            const stats = await pc.getStats();
            if (session !== this.RTCSession || !this.userIsCurrent()) return;
            let tx = 0, rx = 0;
            stats.forEach(report => {
                if ((report.kind || report.mediaType) !== "audio") return;
                if (report.type === "outbound-rtp") tx += report.packetsSent || 0;
                if (report.type === "inbound-rtp") rx += report.packetsReceived || 0;
            });
            const now = Date.now();
            if (tx > this.mediaStatus.tx) this.mediaLastTx = now;
            if (rx > this.mediaStatus.rx) this.mediaLastRx = now;
            const track = pc.getSenders().find(sender => sender.track?.kind === "audio")?.track;
            const muted = !!session?.isMuted().audio;
            const mic = !!track && track.readyState === "live";
            const audio = document.getElementById("remoteAudio") as HTMLAudioElement | null;
            const playing = !!this.remoteAudioStream && !!audio && !audio.paused && !this.playbackBlocked;
            const flowing = pc.connectionState === "connected" && mic && playing &&
                (muted || now - this.mediaLastTx < 5000) && now - this.mediaLastRx < 5000;
            const failed = this.playbackBlocked || pc.connectionState === "failed" || (!flowing && now - this.mediaSince > 15000);
            this.mediaStatus = { state: flowing ? "connected" : failed ? "failed" : "connecting", tx, rx, mic, muted,
                error: this.playbackBlocked ? "Tonwiedergabe blockiert. Bitte Ton einschalten." :
                    failed ? "Audioverbindung unvollständig. Bitte auflegen und erneut versuchen." : "" };
            this.triggerUpdate();
        } catch { /* A peer connection may close while getStats is pending. */ }
        finally { this.mediaPolling = false; }
    }

    private callTimerHandle: ReturnType<typeof setInterval> | null = null;

    private lifecycleStopped = false;
    private initialUserId = "";
    private retryTimer: ReturnType<typeof setTimeout> | null = null;
    private userIsCurrent(): boolean {
        const current = (document.querySelector("home-assistant") as any)?.hass;
        return !this.lifecycleStopped && !!this.initialUserId && current?.user?.id === this.initialUserId;
    }
    private stopClient(): void {
        this.lifecycleStopped = true;
        if (this.retryTimer !== null) clearTimeout(this.retryTimer);
        if (this.visibilityRecoveryTimeout !== null) clearTimeout(this.visibilityRecoveryTimeout);
        if (this.heartBeatHandle !== null) clearInterval(this.heartBeatHandle);
        try { this.RTCSession?.terminate(); } catch { /* Session may already have ended. */ }
        this.ua?.stop();
        this.stopIncomingRingtone(); this.stopOutgoingTone(); this.stopCallTimer(); this.resetMedia();
        this.clearRemoteAudio();
        if (this.config) this.config.users = [];
        if (this.user) this.user.password = "";
    }
    private wssUrl!: string;
    private iceCandidateTimeout: ReturnType<typeof setTimeout> | null = null;
    private visibilityRecoveryTimeout: ReturnType<typeof setTimeout> | null = null;

    private recoverVisibleCall = (): void => {
        if (!this.userIsCurrent() || document.visibilityState !== "visible") return;
        const session = this.RTCSession;
        if (session) {
            const state = session.connection?.connectionState;
            if (session.isEnded() || state === "closed" || state === "failed") {
                this.callNotice = "Gespräch unterbrochen. Du kannst erneut Gegensprechen starten.";
                if (!session.isEnded()) session.terminate();
                // TODO review on S25: WebView suspension may omit the terminal event.
                if (this.RTCSession === session) this.finishSession(session);
            } else if (session.isEstablished()) {
                this.mediaSince = Date.now(); // Allow media to resume after suspension.
                void this.resumeAudio();
            }
        }
        this.triggerUpdate();
        if (this.visibilityRecoveryTimeout !== null) clearTimeout(this.visibilityRecoveryTimeout);
        this.visibilityRecoveryTimeout = setTimeout(() => {
            this.visibilityRecoveryTimeout = null;
            if (!this.userIsCurrent() || document.visibilityState !== "visible" || this.registered) return;
            // JsSIP reconnects its transport. Recreating the UA would discard a live dialog.
            if (this.RTCSession) { this.ua.start(); return; }
            this.ua.stop(); this.ua = this.setupUA(); this.ua.start();
        }, 4000);
    };

    private finishSession(session: RTCSession): void {
        if (this.RTCSession !== session) return; // A late event must not erase a newer call.
        this.RTCSession = null;
        this.remoteVideoStream = null; this.remoteAudioStream = null;
        this.stopCallTimer(); this.resetMedia(); this.clearRemoteAudio();
        this.stopOutgoingTone(); this.stopIncomingRingtone();
        window.dispatchEvent(new Event("sipcore-call-ended"));
        this.triggerUpdate();
    }

    public remoteAudioStream: MediaStream | null = null;
    public remoteVideoStream: MediaStream | null = null;

    public incomingAudio: HTMLAudioElement | null = null;
    public outgoingAudio: HTMLAudioElement | null = null;

    constructor() {
        // Get hass instance
        const homeAssistant = document.querySelector("home-assistant");
        if (!homeAssistant) {
            throw new Error("Home Assistant element not found");
        }
        this.hass = (homeAssistant as any).hass;

        // Bind event handlers
        this.handleRemoteTrackEvent = this.handleRemoteTrackEvent.bind(this);
        this.handleIceGatheringStateChangeEvent = this.handleIceGatheringStateChangeEvent.bind(this);
    }

    /** Returns the remote extension. Returns `null` if not in a call */
    get remoteExtension(): string | null {
        return this.RTCSession?.remote_identity.uri.user || null;
    }

    /** Returns the remote display name if available, otherwise the extension. Returns `null` if not in a call */
    get remoteName(): string | null {
        return this.RTCSession?.remote_identity.display_name || this.RTCSession?.remote_identity.uri.user || null;
    }

    get registered(): boolean {
        return this.ua.isRegistered();
    }

    private async fetchWSSUrl(): Promise<string> {
        if (this.config.custom_wss_url) {
            console.debug("Using custom WSS URL:", this.config.custom_wss_url);
            return this.config.custom_wss_url;
        }

        // async fetch ingress entry
        const token = this.hass.auth.data.access_token;
        try {
            const resp = await fetch("/api/sip-core/asterisk-ingress", {
                method: "GET",
                headers: {
                    Authorization: `Bearer ${token}`,
                },
            });
            if (resp.ok) {
                const data = await resp.json();
                const wssProtocol = window.location.protocol == "https:" ? "wss" : "ws";
                console.debug("Ingress entry fetched:", data.ingress_entry);
                return `${wssProtocol}://${window.location.host}${data.ingress_entry}/ws`;
            } else {
                throw new Error(`Failed to fetch ingress entry: ${resp.statusText}`);
            }
        } catch (error) {
            console.error("Error fetching ingress entry:", error);
            throw new Error("No ingress entry or custom WSS URL provided");
        }
    }

    private async callOptions(receiveDoorVideo = false): Promise<CallOptions> {
        let micStream: MediaStream | undefined = undefined;
        if (this.AudioInputId !== null) {
            console.debug(`Using audio input device: ${this.AudioInputId}`);
            try {
                micStream = await navigator.mediaDevices.getUserMedia({
                    audio: {
                        deviceId: { exact: this.AudioInputId },
                    },
                    video: this.config.sip_video,
                });
            } catch (err) {
                console.error(`Error getting audio input: ${err}`);
                micStream = undefined;
            }
        }

        if (this.AudioOutputId !== null) {
            console.debug(`Using audio output device: ${this.AudioOutputId}`);
            let audioElement = document.getElementById("remoteAudio") as any;
            try {
                await audioElement.setSinkId(this.AudioOutputId);
            } catch (err) {
                console.error(`Error setting audio output: ${err}`);
            }
        }

        return {
            mediaConstraints: {
                audio: true,
                video: this.config.sip_video,
            },
            mediaStream: micStream,
            // Both VTO2000A SIP profiles answer with video before audio, even for audio-only offers.
            // Physical media acceptance is required separately for each configured VTO.
            // JsSIP emits peerconnection before adding the microphone tracks.
            // Receive-only creates the matching SDP order without camera access.
            // Device interoperability still requires a real VTO call test.
            eventHandlers: receiveDoorVideo ? {
                peerconnection: ({ peerconnection }: { peerconnection: RTCPeerConnection }) => {
                    peerconnection.addTransceiver("video", { direction: "recvonly" });
                },
            } : {},
            rtcConstraints: {
                offerToReceiveAudio: true,
                offerToReceiveVideo: this.config.sip_video,
            },
            pcConfig: this.config.ice_config,
        };
    }

    get callState(): CALLSTATE {
        if (this.RTCSession?.isEstablished()) {
            return CALLSTATE.CONNECTED;
        } else if (this.RTCSession?.connection?.connectionState === "connecting") {
            return CALLSTATE.CONNECTING;
        } else if (this.RTCSession?.isInProgress()) {
            return this.RTCSession?.direction === "incoming" ? CALLSTATE.INCOMING : CALLSTATE.OUTGOING;
        }
        return CALLSTATE.IDLE;
    }

    /** Returns call duration in format `0:00` */
    get callDuration(): string {
        if (this.RTCSession?.start_time) {
            var delta = Math.floor((Date.now() - this.RTCSession.start_time.getTime()) / 1000);
            var minutes = Math.floor(delta / 60);
            var seconds = delta % 60;
            return `${minutes}:${seconds < 10 ? "0" : ""}${seconds}`;
        }
        return "0:00";
    }

    get AudioOutputId(): string | null {
        return localStorage.getItem("sipcore-audio-output");
    }

    set AudioOutputId(deviceId: string | null) {
        if (deviceId === null) {
            localStorage.removeItem("sipcore-audio-output");
        } else {
            localStorage.setItem("sipcore-audio-output", deviceId);
        }
        console.debug(`Audio output set to ${deviceId}`);
    }

    get AudioInputId(): string | null {
        return localStorage.getItem("sipcore-audio-input");
    }

    set AudioInputId(deviceId: string | null) {
        if (deviceId === null) {
            localStorage.removeItem("sipcore-audio-input");
        } else {
            localStorage.setItem("sipcore-audio-input", deviceId);
        }
        console.debug(`Audio input set to ${deviceId}`);
    }

    private async setupAudio() {
        this.incomingAudio = new Audio(this.config.incomingRingtoneUrl);
        this.outgoingAudio = new Audio(this.config.outgoingRingtoneUrl);
        this.incomingAudio.loop = true;
        this.outgoingAudio.loop = true;

        let audioElement = document.createElement("audio") as any;
        audioElement.id = "remoteAudio";
        audioElement.autoplay = true;
        audioElement.style.display = "none";
        document.body.appendChild(audioElement);
    }

    private setupPopup() {
        let POPUP_COMPONENT = this.config.popup_override_component || "sip-call-dialog";
        if (document.getElementsByTagName(POPUP_COMPONENT).length < 1) {
            document.body.appendChild(document.createElement(POPUP_COMPONENT));
        }
    }

    private clearRemoteAudio(): void {
        const audio = document.getElementById("remoteAudio") as HTMLAudioElement | null;
        if (audio) { audio.pause(); audio.srcObject = null; }
        this.playbackBlocked = false;
    }

    /** Retry playback directly from a user gesture if autoplay was denied. */
    public async resumeAudio(): Promise<void> {
        const session = this.RTCSession;
        const audio = document.getElementById("remoteAudio") as HTMLAudioElement | null;
        if (!session || !audio?.srcObject || !this.userIsCurrent()) return;
        try {
            await audio.play();
            if (this.RTCSession !== session) return;
            this.playbackBlocked = false;
        } catch {
            if (this.RTCSession !== session) return;
            this.playbackBlocked = true;
        }
        if (session.isEstablished()) await this.sampleMedia();
        this.triggerUpdate();
    }

    /**
     * Browsers suspend a hidden tab's JS timers (including the UA's own
     * heartbeat/registration-retry timers), which can leave the WebSocket
     * silently dead by the time the tab becomes visible again - most
     * noticeable on an always-on kiosk display whose screen turns off on a
     * timer. Neither `registered`/`unregistered`/`registrationFailed` fire in
     * that case, since nothing ever told the UA the transport failed. Watch
     * for the page becoming visible again and, if the UA still isn't
     * registered a few seconds later (and no call is in progress), restart
     * it explicitly rather than leaving the client silently unreachable
     * until something else notices.
     */
    private setupVisibilityRecovery() {
        document.addEventListener("visibilitychange", this.recoverVisibleCall);
        window.addEventListener("pageshow", this.recoverVisibleCall);
    }

    private startCallTimer() {
        this.callTimerHandle = setInterval(() => {
            this.triggerUpdate();
        }, 1000);
    }

    private stopCallTimer() {
        if (this.callTimerHandle) {
            clearInterval(this.callTimerHandle);
            this.callTimerHandle = null;
        }
    }

    async init() {
        this.initialUserId = this.hass.user.id;
        this.config = await this.fetchConfig(this.hass);
        window.addEventListener("location-changed", () => {
            // Navigation must not revive an old account; refresh config on full load.
            if (!this.userIsCurrent()) this.stopClient();
        });
        this.wssUrl = await this.fetchWSSUrl();
        if (!this.config.custom_wss_url) await this.createHassioSession();
        await this.setupAudio();
        await this.setupUser();

        console.debug(`Connecting to ${this.wssUrl}...`);
        this.ua.start();
        this.setupVisibilityRecovery();
        if (this.config.popup_config !== null) {
            this.setupPopup();
        }
        this.triggerUpdate();

        // Calls require an explicit user action; URL parameters never initiate calls.
        // A hidden/cached page is not a logout. Keep the dialog and media alive.
        // If Android destroys the WebView, the PBX's RTP timeout releases the orphan.
        const guard = setInterval(() => {
            if (!this.userIsCurrent()) { clearInterval(guard); this.stopClient(); }
        }, 1000);

    }

    private async setupUser(): Promise<void> {
        const currentUserId = this.hass.user.id;
        const currentUserName = this.hass.user.name;

        // 1. Check exact match by User ID
        let matchedUser = this.config.users.find((user) => user.ha_username === currentUserId);

        // 2. Check match by User Name (if no ID match)
        if (!matchedUser) {
            matchedUser = this.config.users.find((user) => user.ha_username === currentUserName);
        }

        if (matchedUser) {
            this.user = matchedUser;
        } else {
            console.warn(`No matching SIP user found for Home Assistant user: ${currentUserName} (${currentUserId}). Using backup user.`);
            throw new Error("No SIP account assigned to this HA user");
        }
        console.debug(`Selected user: ${this.user.ha_username} (${this.user.extension})`);
        this.ua = this.setupUA();
    }

    private async fetchConfig(hass: any): Promise<SIPCoreConfig> {
        const token = hass.auth.data.access_token;
        const resp = await fetch("/api/sip-core/config?t=" + Date.now(), {
            method: "GET",
            headers: {
                Authorization: `Bearer ${token}`,
            },
        });
        if (resp.ok) {
            const config: SIPCoreConfig = await resp.json();
            // Do not log SIP credentials.
            return config;
        } else {
            console.error("No SIP-Core config found at /config/www/sip-config.json!");
            throw new Error(`Failed to fetch sip-config.json: ${resp.statusText}`);
        }
    }

    playIncomingRingtone(): void {
        if (this.incomingAudio) {
            this.incomingAudio.src = this.config.incomingRingtoneUrl;
            this.incomingAudio.play().catch((error) => {
                console.error("Incoming ringtone failed:", error);
            });
        }
    }

    stopIncomingRingtone(): void {
        if (this.incomingAudio) {
            this.incomingAudio.pause();
            this.incomingAudio.currentTime = 0;
            this.incomingAudio.src = "";
            this.incomingAudio.load();
        }
    }

    playOutgoingTone(): void {
        if (this.outgoingAudio) {
            this.outgoingAudio.src = this.config.outgoingRingtoneUrl;
            this.outgoingAudio.play().catch((error) => {
                console.error("Outgoing ringtone failed:", error);
            });
        }
    }

    stopOutgoingTone(): void {
        if (this.outgoingAudio) {
            this.outgoingAudio.pause();
            this.outgoingAudio.currentTime = 0;
            this.outgoingAudio.src = "";
            this.outgoingAudio.load();
        }
    }

    async answerCall() {
        if (this.callState !== CALLSTATE.INCOMING) {
            console.warn("Not in incoming call state. Cannot answer.");
            return;
        }
        if (!this.userIsCurrent()) return;
        const session = this.RTCSession;
        const options = await this.callOptions();
        // Permission prompts can outlive the caller or an answer on another device.
        if (!this.userIsCurrent() || this.RTCSession !== session || !session?.isInProgress()) {
            options.mediaStream?.getTracks().forEach(track => track.stop());
            return;
        }
        try { session.answer(options); }
        catch (error) {
            options.mediaStream?.getTracks().forEach(track => track.stop());
            throw error;
        }
        this.triggerUpdate();
    }

    async endCall() {
        this.RTCSession?.terminate();
        this.triggerUpdate();
    }

    async startCall(extension: string) {
        if (!this.userIsCurrent() || this.RTCSession) return;
        const options = await this.callOptions(this.config?.door_extensions?.includes(extension) === true);
        if (!this.userIsCurrent() || this.RTCSession) {
            options.mediaStream?.getTracks().forEach(track => track.stop());
            return;
        }
        this.ua.call(extension, options);
    }

    /** Dispatches a `sipcore-update` event */
    triggerUpdate() {
        window.dispatchEvent(new Event("sipcore-update"));
    }

    private setupUA(): UA {
        const socket = new WebSocketInterface(this.wssUrl);
        const ua = new UA({
            sockets: [socket],
            uri: `${this.user.extension}@${this.config.pbx_server || window.location.host}`,
            authorization_user: this.user.extension,
            display_name: this.user.display_name || this.user.ha_username,
            password: this.user.password,
            register: true,
            register_expires: 120,
        });

        ua.on("registered", (e) => {
            console.info("Registered");
            this.triggerUpdate();

            if (this.heartBeatHandle != null) {
                clearInterval(this.heartBeatHandle);
            }
            this.heartBeatHandle = setInterval(() => {
                console.debug("Sending heartbeat");
                if (this.userIsCurrent()) socket.send("\r\n\r\n");
            }, this.heartBeatIntervalMs);
        });
        ua.on("unregistered", (e) => {
            console.warn("Unregistered");
            this.triggerUpdate();
            if (this.heartBeatHandle != null) {
                clearInterval(this.heartBeatHandle);
            }
        });
        ua.on("registrationFailed", (e) => {
            console.error("Registration failed:", e);
            this.triggerUpdate();
            if (this.heartBeatHandle != null) {
                clearInterval(this.heartBeatHandle);
            }

            if (e.cause === "Connection Error") {
                console.error("Connection error. Retrying...");
                this.retryTimer = setTimeout(() => {
                    if (this.userIsCurrent()) this.ua.start();
                }, 5000);
            }
        });
        ua.on("newRTCSession", (e: RTCSessionEvent) => {
            console.debug(`New RTC Session: ${e.originator}`);
            if (!this.userIsCurrent()) { e.session.terminate(); return; }

            if (this.RTCSession !== null) {
                console.debug("Terminating new RTC session");
                e.session.terminate();
                return;
            }
            this.RTCSession = e.session;
            this.callNotice = "";
            // Correlate a local INVITE with a delayed HA offer, even after decline.
            // This identifies a call only; Asterisk still authorizes every pickup.
            const pickup = e.originator === "remote" ? e.request.getHeader("X-Jarvis-Pickup") : null;
            if (pickup && /^\*991[0-9]+\.[0-9]+$/.test(pickup)) e.session.data.jarvisPickup = pickup;

            this.playbackBlocked = false;

            e.session.on("failed", (event: EndEvent) => {
                console.warn("Call failed:", event);
                if (this.RTCSession !== e.session) return;
                this.callNotice = "Gespräch konnte nicht verbunden werden. Bitte erneut versuchen.";
                this.finishSession(e.session);
            });
            e.session.on("ended", (event: EndEvent) => {
                console.info("Call ended:", event);
                this.finishSession(e.session);
            });
            e.session.on("accepted", (_event: IncomingEvent) => {
                if (this.RTCSession !== e.session || !this.userIsCurrent()) return;
                console.info("Call accepted");
                this.startCallTimer();
                this.monitorMedia();
                // Some outgoing Asterisk answers have a receiving audio track without
                // a track event. Reconcile the negotiated receiver at answer time.
                const receiver = e.session.connection.getReceivers().find(r => r.track.kind === "audio" && r.track.readyState === "live");
                const audio = document.getElementById("remoteAudio") as HTMLAudioElement | null;
                if (!this.remoteAudioStream && receiver && audio) {
                    this.remoteAudioStream = new MediaStream([receiver.track]);
                    audio.srcObject = this.remoteAudioStream;
                    void this.resumeAudio();
                }

                this.stopOutgoingTone();
                this.stopIncomingRingtone();
                this.triggerUpdate();
            });

            e.session.on("icecandidate", (e: IceCandidateEvent) => {
                console.debug("ICE candidate:", e.candidate?.candidate);
                if (this.iceCandidateTimeout != null) {
                    clearTimeout(this.iceCandidateTimeout);
                }

                this.iceCandidateTimeout = setTimeout(() => {
                    console.debug("ICE stopped gathering candidates due to timeout");
                    e.ready();
                }, this.config.ice_config.iceGatheringTimeout || 5000);
            });

            window.dispatchEvent(new Event("sipcore-call-started"));

            switch (e.session.direction) {
                case "incoming":
                    console.info("Incoming call");
                    this.triggerUpdate();
                    this.playIncomingRingtone();

                    e.session.on("peerconnection", (e: PeerConnectionEvent) => {
                        console.debug("Incoming call peer connection established");

                        e.peerconnection.addEventListener("track", this.handleRemoteTrackEvent);
                        e.peerconnection.addEventListener(
                            "icegatheringstatechange",
                            this.handleIceGatheringStateChangeEvent,
                        );
                    });

                    if (this.config.auto_answer) {
                        console.info("Auto answering call...");
                        this.answerCall();
                    }
                    break;

                case "outgoing":
                    console.info("Outgoing call");
                    this.playOutgoingTone();
                    this.triggerUpdate();

                    e.session.connection.addEventListener("track", this.handleRemoteTrackEvent);
                    e.session.connection.addEventListener(
                        "icegatheringstatechange",
                        this.handleIceGatheringStateChangeEvent,
                    );
                    break;
            }
        });
        return ua;
    }

    private handleIceGatheringStateChangeEvent(e: any) {
        console.debug("ICE gathering state changed:", e.target?.iceGatheringState);
        if (e.target?.iceGatheringState === "complete") {
            console.debug("ICE gathering complete");
            if (this.iceCandidateTimeout != null) {
                clearTimeout(this.iceCandidateTimeout);
            }
        }
    }

    private async handleRemoteTrackEvent(e: RTCTrackEvent) {
        // Ignore a late track from a peer connection belonging to an ended call.
        if (!this.userIsCurrent() || e.target !== this.RTCSession?.connection) return;
        let stream: MediaStream;
        if (e.streams.length > 0) {
            console.debug(`Received remote streams amount: ${e.streams.length}. Using first stream...`);
            stream = e.streams[0];
        } else {
            console.debug("No associated streams. Creating new stream...");
            stream = new MediaStream();
            stream.addTrack(e.track);
        }

        const remoteAudio = document.getElementById("remoteAudio") as HTMLAudioElement | null;
        if (e.track.kind === "audio" && remoteAudio && remoteAudio.srcObject != stream) {
            this.remoteAudioStream = stream;
            remoteAudio.srcObject = new MediaStream(stream.getAudioTracks());
            await this.resumeAudio();
        }

        if (e.track.kind === "video") {
            console.debug("Received remote video track");
            this.remoteVideoStream = stream;
        }

        this.triggerUpdate();
    }

    // borrowed from https://github.com/lovelylain/ha-addon-iframe-card/blob/main/src/hassio-ingress.ts
    private setIngressCookie(session: string): string {
        document.cookie = `ingress_session=${session};path=/api/hassio_ingress/;SameSite=Strict${
            location.protocol === "https:" ? ";Secure" : ""
        }`;
        return session;
    }

    private async createHassioSession(): Promise<void> {
        try {
            const resp: { session: string } = await this.hass.callWS({
                type: "supervisor/api",
                endpoint: "/ingress/session",
                method: "post",
            });
            this.setIngressCookie(resp.session);
        } catch (error) {
            if ((error as any)?.code === "unknown_command") {
                console.info("Home Assistant Supervisor API not available. Assuming not running on Home Assistant OS.");
            } else {
                console.error("Error creating Hass.io session:", error);
                throw error;
            }
        }
    }

    private async validateHassioSession(session: string) {
        await this.hass.callWS({
            type: "supervisor/api",
            endpoint: "/ingress/validate_session",
            method: "post",
            data: { session },
        });
        this.setIngressCookie(session);
    }

    /** Returns a list of audio devices of the specified kind */
    async getAudioDevices(audioKind: AUDIO_DEVICE_KIND) {
        console.debug(`Fetching audio devices of kind: ${audioKind}`);
        // first get permission to use audio devices
        let stream = await navigator.mediaDevices.getUserMedia({ audio: true });
        stream.getTracks().forEach((track) => track.stop());

        const devices = await navigator.mediaDevices.enumerateDevices();
        return devices.filter((device) => device.kind == audioKind);
    }
}

/** @hidden */
const sipCore = new SIPCore();
await sipCore.init().catch((error) => {
    console.error("Error initializing SIP Core:", error);
});
(window as any).sipCore = sipCore;
export { sipCore };
