<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { Toolbar } from "@svar-ui/svelte-toolbar";
    import type { IToolbarItem } from "@svar-ui/svelte-toolbar";
    import { bridgeCommand } from "@tslib/bridgecommand";

    export let active: "decks" | "add" | "browse" | "stats" | "sync" = "decks";

    const links: Array<{
        id: typeof active;
        text: string;
        href?: string;
        cmd?: string;
    }> = [
        { id: "decks", text: "Decks", href: "/deck-browser" },
        { id: "add", text: "Add", href: "/editor" },
        { id: "browse", text: "Browse", href: "/browser" },
        { id: "stats", text: "Stats", href: "/graphs" },
        { id: "sync", text: "Sync", cmd: "sync" },
    ];

    $: items = [
        { comp: "spacer" },
        ...links.map((link) => ({
            id: link.id,
            comp: "button",
            text: link.text,
            type: active === link.id ? "primary" : undefined,
            handler: () => {
                if (link.href) {
                    window.location.href = link.href;
                } else if (link.cmd) {
                    bridgeCommand(link.cmd);
                }
            },
        })),
        { comp: "spacer" },
    ] satisfies IToolbarItem[];
</script>

<Toolbar {items} />
