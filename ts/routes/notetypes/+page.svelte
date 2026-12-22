<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { getNotetypeNamesAndCounts, removeNotetype } from "@generated/backend";
    import { Button, Text } from "@svar-ui/svelte-core";
    import { Grid } from "@svar-ui/svelte-grid";
    import type { IColumn } from "@svar-ui/svelte-grid";
    import { bridgeCommand } from "@tslib/bridgecommand";
    import { onMount } from "svelte";

    let notetypes: Array<{ id: string; name: string; notes: number }> = [];
    let query = "";
    let selectedId = "";

    const columns: IColumn[] = [
        { id: "name", header: "Note Type", flexgrow: 1 },
        { id: "notes", header: "Notes", width: 90 },
    ];

    $: filtered = notetypes.filter((n) =>
        n.name.toLowerCase().includes(query.trim().toLowerCase()),
    );

    async function loadNotetypes(): Promise<void> {
        try {
            const resp = await getNotetypeNamesAndCounts({});
            notetypes = resp.entries.map((e) => ({
                id: e.id.toString(),
                name: e.name,
                notes: e.useCount,
            }));
            if (!selectedId && notetypes.length > 0) {
                selectedId = notetypes[0].id;
            }
        } catch {
            // Leave existing list untouched if backend is unavailable.
        }
    }

    async function action(cmd: string): Promise<void> {
        if (cmd === "fields") {
            window.location.href = "/fields";
            return;
        }
        if (cmd === "cards") {
            window.location.href = "/card-templates";
            return;
        }
        if (cmd === "delete" && selectedId) {
            if (!window.confirm("Delete the selected note type?")) return;
            await removeNotetype({ ntid: BigInt(selectedId) });
            selectedId = "";
            await loadNotetypes();
            return;
        }
        bridgeCommand(`notetypes:${cmd}:${selectedId}`);
    }

    onMount(() => {
        loadNotetypes();
    });
</script>

<main class="page-body">
    <Text
        bind:value={query}
        placeholder="Filter note types…"
        icon="wxi-search"
        css="wx-icon-left"
        clear
    />

    <div class="layout">
        <div class="grid-host">
            <Grid
                data={filtered}
                {columns}
                onselectrow={(ev: { id?: string | number }) => {
                    if (ev.id !== undefined) selectedId = String(ev.id);
                }}
            />
        </div>

        <div class="side-actions">
            <Button type="secondary block" onclick={() => bridgeCommand("close")}>
                Close
            </Button>
            <Button type="primary block" onclick={() => action("add")}>Add</Button>
            <Button type="secondary block" onclick={() => action("rename")}>
                Rename
            </Button>
            <Button type="danger block" onclick={() => action("delete")}>
                Delete
            </Button>
            <Button type="secondary block" onclick={() => action("fields")}>
                Fields
            </Button>
            <Button type="secondary block" onclick={() => action("cards")}>
                Cards
            </Button>
            <Button type="secondary block" onclick={() => action("options")}>
                Options
            </Button>
            <Button type="secondary block" onclick={() => bridgeCommand("help:notetypes")}>
                Help
            </Button>
        </div>
    </div>
</main>

<style>
    .page-body {
        height: 100%;
        display: flex;
        flex-direction: column;
        gap: 12px;
        padding: 16px;
    }

    .layout {
        flex: 1;
        min-height: 0;
        display: flex;
        gap: 12px;
    }

    .grid-host {
        flex: 1;
        min-height: 0;
    }

    .side-actions {
        width: 140px;
        display: flex;
        flex-direction: column;
        gap: 6px;
    }
</style>
