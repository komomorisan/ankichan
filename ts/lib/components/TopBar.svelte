<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { Menu as MenuIcon } from "@lucide/svelte";
    import { Menu, Portal, Tabs } from "@skeletonlabs/skeleton-svelte";
    import { bridgeCommand } from "@tslib/bridgecommand";

    export let active: "decks" | "add" | "browse" | "stats" | "sync" = "decks";

    const tabs: Array<{
        value: typeof active;
        label: string;
        href?: string;
        cmd?: string;
    }> = [
        { value: "decks", label: "Decks", href: "/deck-browser" },
        { value: "add", label: "Add", href: "/editor" },
        { value: "browse", label: "Browse", href: "/browser" },
        { value: "stats", label: "Stats", href: "/graphs" },
        { value: "sync", label: "Sync", cmd: "sync" },
    ];

    const menuActions: Array<{
        value: string;
        label: string;
        href?: string;
        cmd?: string;
        separatorBefore?: boolean;
    }> = [
        { value: "preferences", label: "Preferences", href: "/preferences" },
        { value: "import", label: "Import…", href: "/import-page", separatorBefore: true },
        { value: "export", label: "Export…", cmd: "export" },
        { value: "addons", label: "Add-ons", cmd: "addons", separatorBefore: true },
        { value: "notetypes", label: "Manage Note Types", cmd: "notetypes" },
        { value: "profiles", label: "Switch Profile", cmd: "profiles" },
        { value: "about", label: "About Anki", cmd: "about", separatorBefore: true },
    ];

    function handleTabChange(details: { value: string }): void {
        const target = tabs.find((t) => t.value === details.value);
        if (!target) return;
        if (target.href) {
            window.location.href = target.href;
        } else if (target.cmd) {
            bridgeCommand(target.cmd);
        }
    }

    function handleMenuSelect(details: { value: string }): void {
        const target = menuActions.find((a) => a.value === details.value);
        if (!target) return;
        if (target.href) {
            window.location.href = target.href;
        } else if (target.cmd) {
            bridgeCommand(target.cmd);
        }
    }
</script>

<header class="flex items-center justify-between gap-2 px-3 py-1.5 border-b border-surface-200-800">
    <div class="w-9 shrink-0"></div>

    <Tabs value={active} onValueChange={handleTabChange}>
        <Tabs.List class="flex items-center justify-center">
            {#each tabs as tab (tab.value)}
                <Tabs.Trigger value={tab.value}>{tab.label}</Tabs.Trigger>
            {/each}
            <Tabs.Indicator />
        </Tabs.List>
    </Tabs>

    <div class="shrink-0">
        <Menu onSelect={handleMenuSelect}>
            <Menu.Trigger
                class="btn-icon hover:preset-tonal"
                aria-label="Menu"
                title="Menu"
            >
                <MenuIcon size={18} />
            </Menu.Trigger>
            <Portal>
                <Menu.Positioner>
                    <Menu.Content>
                        {#each menuActions as action (action.value)}
                            {#if action.separatorBefore}
                                <Menu.Separator />
                            {/if}
                            <Menu.Item value={action.value}>
                                <Menu.ItemText>{action.label}</Menu.ItemText>
                            </Menu.Item>
                        {/each}
                    </Menu.Content>
                </Menu.Positioner>
            </Portal>
        </Menu>
    </div>
</header>
