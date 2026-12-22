<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { browserRowForId, searchCards } from "@generated/backend";
    import { Button, Text } from "@svar-ui/svelte-core";
    import { Grid } from "@svar-ui/svelte-grid";
    import type { IColumn } from "@svar-ui/svelte-grid";
    import { onMount } from "svelte";

    import TopToolbar from "#lib/components/TopToolbar.svelte";

    interface BrowserCardRow {
        id: string;
        sortField: string;
        deck: string;
        due: string;
        notetype: string;
        cardType: string;
    }

    let query = "deck:current";
    let selectedRowId: string | null = null;
    let rows: BrowserCardRow[] = [];

    const columns: IColumn[] = [
        { id: "sortField", header: "Sort Field", flexgrow: 1 },
        { id: "deck", header: "Deck", width: 150 },
        { id: "due", header: "Due", width: 110 },
        { id: "notetype", header: "Note Type", width: 140 },
        { id: "cardType", header: "Card", width: 110 },
    ];

    const sidebarScopes = [
        { id: "deck:current", label: "Current Deck" },
        { id: "is:due", label: "Due" },
        { id: "is:new", label: "New" },
        { id: "is:suspended", label: "Suspended" },
        { id: "is:buried", label: "Buried" },
        { id: "flag:1", label: "Red Flag" },
    ];

    async function runSearch(): Promise<void> {
        try {
            const resp = await searchCards({ search: query.trim() });
            const ids = resp.ids.slice(0, 100);
            rows = await Promise.all(
                ids.map(async (rawId) => {
                    const row = await browserRowForId({ val: rawId });
                    const cells = row.cells.map((c) => c.text);
                    return {
                        id: rawId.toString(),
                        sortField: cells[0] ?? "",
                        deck: cells[1] ?? "",
                        due: cells[2] ?? "",
                        notetype: cells[3] ?? "",
                        cardType: cells[4] ?? "",
                    };
                }),
            );
        } catch {
            rows = [];
        }
    }

    function openSelectedCard(): void {
        if (selectedRowId) {
            window.location.href = `/card-info/${selectedRowId}`;
        }
    }

    onMount(() => {
        runSearch();
    });
</script>

<div class="page-shell">
    <TopToolbar active="browse" />

    <div class="search-row">
        <Text
            bind:value={query}
            placeholder="Search cards (e.g. deck:Default is:due)…"
            icon="wxi-search"
            css="wx-icon-left"
            clear
            onchange={(ev) => {
                if (!ev.input) runSearch();
            }}
        />
        <Button onclick={runSearch}>Search</Button>
        <Button onclick={openSelectedCard} disabled={!selectedRowId}>Info</Button>
        <Button type="primary" onclick={openSelectedCard} disabled={!selectedRowId}>
            Preview
        </Button>
    </div>

    <div class="browser-split">
        <aside class="sidebar">
            {#each sidebarScopes as scope (scope.id)}
                <Button
                    type={query === scope.id ? "primary block" : "secondary block"}
                    onclick={() => {
                        query = scope.id;
                        runSearch();
                    }}
                >
                    {scope.label}
                </Button>
            {/each}
        </aside>

        <section class="grid-host">
            <Grid
                data={rows}
                {columns}
                onselectrow={(ev: { id?: string | number }) => {
                    selectedRowId = ev.id !== undefined ? String(ev.id) : null;
                }}
            />
        </section>
    </div>
</div>

<style>
    .page-shell {
        height: 100%;
        display: flex;
        flex-direction: column;
    }

    .search-row {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 6px 6px 0 0;
    }

    .browser-split {
        flex: 1;
        min-height: 0;
        display: flex;
        gap: 12px;
        padding: 12px 6px 12px 0;
    }

    .sidebar {
        width: 170px;
        display: flex;
        flex-direction: column;
        gap: 4px;
    }

    .grid-host {
        flex: 1;
        min-width: 0;
        min-height: 0;
    }
</style>
