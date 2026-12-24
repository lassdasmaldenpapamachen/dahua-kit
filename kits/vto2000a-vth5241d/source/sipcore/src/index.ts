// Lovelace can load both a versioned and an unversioned URL. Each bundle has
// its own module cache, so guard the entire startup on the shared page.
const page = window as typeof window & { jarvisSipCoreBoot?: Promise<void> };
if (!page.jarvisSipCoreBoot) {
    page.jarvisSipCoreBoot = (async () => {
        await import(/* webpackMode: "eager" */ "./sip-core");
        await import(/* webpackMode: "eager" */ "./sip-call-dialog");
        await import(/* webpackMode: "eager" */ "./sip-call-card");
        await import(/* webpackMode: "eager" */ "./sip-call-button");
        await import(/* webpackMode: "eager" */ "./sip-contacts-card");
    })();
    page.jarvisSipCoreBoot.catch(() => console.error("SIP Core konnte nicht geladen werden. Bitte Seite neu laden."));
}
