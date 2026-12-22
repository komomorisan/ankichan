<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { Button } from "@svar-ui/svelte-core";
    import { Grid } from "@svar-ui/svelte-grid";
    import type { IColumn } from "@svar-ui/svelte-grid";
    import { bridgeCommand } from "@tslib/bridgecommand";

    export let profiles: string[] = ["User 1"];
    let selected = profiles[0] ?? "";

    const columns: IColumn[] = [
        { id: "name", header: "Profiles", flexgrow: 1 },
    ];

    $: rows = profiles.map((name) => ({ id: name, name }));

    function openProfile(name = selected): void {
        if (name) {
            bridgeCommand(`profile:open:${name}`);
        }
    }
</script>

<main class="profiles-page">
    <div class="profiles-layout">
        <div class="grid-host">
            <Grid
                data={rows}
                {columns}
                onselectrow={(ev: { id?: string | number }) => {
                    if (ev.id !== undefined) selected = String(ev.id);
                }}
            />
        </div>

        <aside class="side-actions">
            <div class="action-group">
                <Button
                    type="primary block"
                    disabled={!selected}
                    onclick={() => openProfile()}
                >
                    Open
                </Button>
                <Button
                    type="secondary block"
                    onclick={() => bridgeCommand("profile:add")}
                >
                    Add
                </Button>
                <Button
                    type="secondary block"
                    disabled={!selected}
                    onclick={() =>
                        selected && bridgeCommand(`profile:rename:${selected}`)}
                >
                    Rename
                </Button>
                <Button
                    type="danger block"
                    disabled={!selected}
                    onclick={() =>
                        selected && bridgeCommand(`profile:delete:${selected}`)}
                >
                    Delete
                </Button>
                <Button
                    type="secondary block"
                    onclick={() => bridgeCommand("quit")}
                >
                    Quit
                </Button>
            </div>

            <div class="action-group">
                <Button
                    type="secondary block"
                    onclick={() => bridgeCommand("profile:backup")}
                >
                    Open Backup…
                </Button>
                <Button
                    type="secondary block"
                    onclick={() => bridgeCommand("profile:downgrade")}
                >
                    Downgrade &amp; Quit
                </Button>
            </div>
        </aside>
    </div>
</main>

<style>
    .profiles-page {
        height: 100%;
        padding: 12px;
        box-sizing: border-box;
    }

    .profiles-layout {
        height: 100%;
        max-width: 480px;
        margin: 0 auto;
        display: flex;
        gap: 12px;
    }

    .grid-host {
        flex: 1;
        min-width: 0;
        min-height: 0;
    }

    .side-actions {
        width: 160px;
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
