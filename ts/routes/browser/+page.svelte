<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { browserRowForId, searchCards, searchNotes } from "@generated/backend";
    import { Button, Segmented, Text } from "@svar-ui/svelte-core";
    import { Grid } from "@svar-ui/svelte-grid";
    import type { IColumn } from "@svar-ui/svelte-grid";
    import { onMount } from "svelte";

    interface BrowserCardRow {
        id: string;
        sortField: string;
        cardType: string;
        due: string;
        deck: string;
    }

    interface SidebarNode {
        id: string;
        name: string;
        query?: string;
        open?: boolean;
        data?: SidebarNode[];
    }

    let mode: "cards" | "notes" = "cards";
    let query = "";
    let sidebarFilter = "";
    let selectedRowId: string | null = null;
    let totalCount = 0;
    let rows: BrowserCardRow[] = [];

    const modeOptions = [
        { id: "cards", label: "Cards" },
        { id: "notes", label: "Notes" },
    ];

    // Matches official Anki 26.11 Browse column order.
    const columns: IColumn[] = [
        { id: "sortField", header: "Sort Field", flexgrow: 1, sort: true },
        { id: "cardType", header: "Card Type", width: 120, sort: true },
        { id: "due", header: "Due", width: 110, sort: true },
        { id: "deck", header: "Deck", width: 140, sort: true },
    ];

    const sidebarColumns: IColumn[] = [
        { id: "name", header: "", flexgrow: 1, treetoggle: true },
    ];

    const allSidebarNodes: SidebarNode[] = [
        { id: "saved", name: "Saved Searches", query: "" },
        {
            id: "today",
            name: "Today",
            open: true,
            data: [
                { id: "today:due", name: "Due", query: "is:due" },
                { id: "today:added", name: "Added", query: "added:1" },
                { id: "today:edited", name: "Edited", query: "edited:1" },
                { id: "today:studied", name: "Studied", query: "rated:1" },
                { id: "today:first", name: "First Review", query: "introduced:1" },
                { id: "today:resched", name: "Rescheduled", query: "rated:1:5" },
                { id: "today:again", name: "Again", query: "rated:1:1" },
                { id: "today:overdue", name: "Overdue", query: "prop:due<0" },
            ],
        },
        {
            id: "flags",
            name: "Flags",
            open: true,
            data: [
                { id: "flag:0", name: "No Flag", query: "flag:0" },
                { id: "flag:1", name: "Red", query: "flag:1" },
                { id: "flag:2", name: "Orange", query: "flag:2" },
                { id: "flag:3", name: "Green", query: "flag:3" },
                { id: "flag:4", name: "Blue", query: "flag:4" },
                { id: "flag:5", name: "Pink", query: "flag:5" },
                { id: "flag:6", name: "Turquoise", query: "flag:6" },
                { id: "flag:7", name: "Purple", query: "flag:7" },
            ],
        },
        {
            id: "state",
            name: "Card State",
            open: true,
            data: [
                { id: "state:new", name: "New", query: "is:new" },
                { id: "state:learn", name: "Learning", query: "is:learn" },
                { id: "state:review", name: "Review", query: "is:review" },
                { id: "state:suspended", name: "Suspended", query: "is:suspended" },
                { id: "state:buried", name: "Buried", query: "is:buried" },
            ],
        },
        { id: "deck:current", name: "Current Deck", query: "deck:current" },
    ];

    function filterTree(nodes: SidebarNode[], term: string): SidebarNode[] {
        const needle = term.trim().toLowerCase();
        if (!needle) return nodes;
        const result: SidebarNode[] = [];
        for (const node of nodes) {
            const matchedChildren = node.data ? filterTree(node.data, needle) : [];
            if (node.name.toLowerCase().includes(needle) || matchedChildren.length > 0) {
                result.push({
                    ...node,
                    open: matchedChildren.length > 0 ? true : node.open,
                    data: matchedChildren.length > 0 ? matchedChildren : undefined,
                });
            }
        }
        return result;
    }

    function findQuery(nodes: SidebarNode[], id: string): string | undefined {
        for (const node of nodes) {
            if (node.id === id) return node.query;
            if (node.data) {
                const found = findQuery(node.data, id);
                if (found !== undefined) return found;
            }
        }
        return undefined;
    }

    $: sidebarRows = filterTree(allSidebarNodes, sidebarFilter);
    $: titleText = `Browse (${selectedRowId ? 1 : 0} of ${totalCount} ${mode} selected)`;
    $: if (typeof document !== "undefined") {
        document.title = titleText;
    }

    async function runSearch(): Promise<void> {
        try {
            const searchFn = mode === "cards" ? searchCards : searchNotes;
            const resp = await searchFn({ search: query.trim() });
            totalCount = resp.ids.length;
            const ids = resp.ids.slice(0, 200);
            rows = await Promise.all(
                ids.map(async (rawId) => {
                    const row = await browserRowForId({ val: rawId });
                    const cells = row.cells.map((c) => c.text);
                    return {
                        id: rawId.toString(),
                        sortField: cells[0] ?? "",
                        cardType: cells[1] ?? "",
                        due: cells[2] ?? "",
                        deck: cells[3] ?? "",
                    };
                }),
            );
            selectedRowId = null;
        } catch {
            totalCount = 0;
            rows = [];
            selectedRowId = null;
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

<div class="browser-shell">
    <aside class="sidebar-pane">
        <div class="sidebar-top">
            <div class="no-shrink">
                <Button
                    icon="wxi-angle-left"
                    title="Back to Decks"
                    onclick={() => (window.location.href = "/deck-browser")}
                />
            </div>
            <div class="grow">
                <Text
                    bind:value={sidebarFilter}
                    placeholder="Sidebar filter"
                    icon="wxi-search"
                    css="wx-icon-left"
                    clear
                />
            </div>
        </div>

        <div class="grid-host">
            <Grid
                tree={true}
                header={false}
                data={sidebarRows}
                columns={sidebarColumns}
                onselectrow={(ev: { id?: string | number }) => {
                    if (ev.id === undefined) return;
                    const q = findQuery(allSidebarNodes, String(ev.id));
                    if (q !== undefined) {
                        query = q;
                        runSearch();
                    }
                }}
            />
        </div>
    </aside>

    <section class="main-pane">
        <div class="search-bar">
            <div class="no-shrink">
                <Segmented
                    options={modeOptions}
                    bind:value={mode}
                    onchange={() => runSearch()}
                />
            </div>
            <div class="grow">
                <Text
                    bind:value={query}
                    placeholder="Search cards (e.g. deck:Default is:due)"
                    icon="wxi-search"
                    css="wx-icon-left"
                    clear
                    onchange={(ev) => {
                        if (!ev.input) runSearch();
                    }}
                />
            </div>
            <div class="action-buttons no-shrink">
                <Button onclick={runSearch}>Search</Button>
                <Button onclick={openSelectedCard} disabled={!selectedRowId}>
                    Info
                </Button>
                <Button
                    type="primary"
                    onclick={openSelectedCard}
                    disabled={!selectedRowId}
                >
                    Preview
                </Button>
            </div>
        </div>

        <div class="grid-host">
            <Grid
                data={rows}
                {columns}
                onselectrow={(ev: { id?: string | number }) => {
                    selectedRowId = ev.id !== undefined ? String(ev.id) : null;
                }}
            />
        </div>
    </section>
</div>

<style>
    .browser-shell {
        height: 100%;
        display: flex;
        gap: 12px;
        padding: 10px 12px 12px;
        box-sizing: border-box;
    }

    .sidebar-pane {
        width: 220px;
        flex-shrink: 0;
        display: flex;
        flex-direction: column;
        gap: 8px;
        min-height: 0;
    }

    .sidebar-top {
        display: flex;
        align-items: center;
        gap: 6px;
    }

    .main-pane {
        flex: 1;
        min-width: 0;
        min-height: 0;
        display: flex;
        flex-direction: column;
        gap: 8px;
    }

    .search-bar {
        display: flex;
        align-items: center;
        gap: 8px;
        min-width: 0;
    }

    .action-buttons {
        display: flex;
        align-items: center;
        gap: 6px;
    }

    .grow {
        flex: 1;
        min-width: 0;
    }

    .no-shrink {
        flex-shrink: 0;
    }

    .grid-host {
        flex: 1;
        min-height: 0;
        min-width: 0;
    }
</style>
