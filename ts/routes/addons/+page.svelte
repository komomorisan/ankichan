<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { Button } from "@svar-ui/svelte-core";
    import { Grid } from "@svar-ui/svelte-grid";
    import type { IColumn } from "@svar-ui/svelte-grid";
    import { bridgeCommand } from "@tslib/bridgecommand";
    import { onMount } from "svelte";

    interface AddonEntry {
        id: string;
        name: string;
        enabled: string;
    }

    let addons: AddonEntry[] = [];
    let selectedId: string | null = null;

    const columns: IColumn[] = [
        { id: "name", header: "Add-on", flexgrow: 1 },
        { id: "enabled", header: "Status", width: 90 },
    ];

    $: selectedAddon = addons.find((a) => a.id === selectedId) ?? null;

    onMount(async () => {
        try {
            const res = await fetch("/_anki/addons/menus");
            if (res.ok) {
                const data = await res.json();
                const actions = data?.menus?.Tools?.actions ?? [];
                addons = actions.map(
                    (act: { id: string; text: string; enabled?: boolean }) => ({
                        id: act.id,
                        name: act.text || act.id,
                        enabled: (act.enabled ?? true) ? "Enabled" : "Disabled",
                    }),
                );
                if (addons.length > 0) {
                    selectedId = addons[0].id;
                }
            }
        } catch {
            // Leave empty when running standalone without addon host.
        }
    });
</script>

<main class="addons-page">
    <p class="notice">Changes will take effect when Anki is restarted.</p>

    <div class="addons-layout">
        <div class="grid-host">
            <Grid
                data={addons}
                {columns}
                onselectrow={(ev: { id?: string | number }) => {
                    selectedId = ev.id !== undefined ? String(ev.id) : null;
                }}
            />
        </div>

        <aside class="side-actions">
            <div class="action-group">
                <Button
                    type="primary block"
                    onclick={() => bridgeCommand("addons:get")}
                >
                    Get Add-ons…
                </Button>
                <Button
                    type="secondary block"
                    onclick={() => bridgeCommand("addons:install_file")}
                >
                    Install from file…
                </Button>
                <Button
                    type="secondary block"
                    onclick={() => bridgeCommand("addons:update")}
                >
                    Check for Updates
                </Button>
            </div>

            <div class="action-group">
                <Button
                    type="secondary block"
                    disabled={!selectedAddon}
                    onclick={() =>
                        selectedAddon &&
                        bridgeCommand(`addons:page:${selectedAddon.id}`)}
                >
                    View Add-on Page
                </Button>
                <Button
                    type="secondary block"
                    disabled={!selectedAddon}
                    onclick={() =>
                        selectedAddon &&
                        bridgeCommand(`addons:config:${selectedAddon.id}`)}
                >
                    Config
                </Button>
                <Button
                    type="secondary block"
                    disabled={!selectedAddon}
                    onclick={() =>
                        selectedAddon &&
                        bridgeCommand(`addons:files:${selectedAddon.id}`)}
                >
                    View Files
                </Button>
                <Button
                    type="secondary block"
                    disabled={!selectedAddon}
                    onclick={() =>
                        selectedAddon &&
                        bridgeCommand(
                            `addons:toggle:${selectedAddon.id}:${selectedAddon.enabled === "Enabled" ? "0" : "1"}`,
                        )}
                >
                    Toggle Enabled
                </Button>
                <Button
                    type="danger block"
                    disabled={!selectedAddon}
                    onclick={() =>
                        selectedAddon &&
                        bridgeCommand(`addons:delete:${selectedAddon.id}`)}
                >
                    Delete
                </Button>
            </div>
        </aside>
    </div>
</main>

<style>
    .addons-page {
        height: 100%;
        display: flex;
        flex-direction: column;
        gap: 10px;
        padding: 12px;
        box-sizing: border-box;
    }

    .notice {
        margin: 0;
        color: var(--wx-color-font-alt);
    }

    .addons-layout {
        flex: 1;
        min-height: 0;
        display: flex;
        gap: 12px;
    }

    .grid-host {
        flex: 1;
        min-width: 0;
        min-height: 0;
    }

    .side-actions {
        width: 170px;
        flex-shrink: 0;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        gap: 16px;
    }

    .action-group {
        display: flex;
        flex-direction: column;
        gap: 6px;
    }
</style>
