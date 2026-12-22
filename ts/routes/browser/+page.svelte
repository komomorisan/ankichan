<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { browserRowForId, searchCards } from "@generated/backend";
    import { onMount } from "svelte";

    import SearchInput from "#lib/components/SearchInput.svelte";
    import SplitPane from "#lib/components/SplitPane.svelte";
    import TopToolbar from "#lib/components/TopToolbar.svelte";
    import TreeItem from "#lib/components/TreeItem.svelte";

    interface BrowserCardRow {
        id: string;
        sortField: string;
        deck: string;
        due: string;
        notetype: string;
        cardType: string;
    }

    let query = "deck:current";
    let selectedScope = "deck:current";
    let selectedRowId: string | null = null;
    export let rows: BrowserCardRow[] = [];

    const sidebarItems = [
        { id: "deck:current", label: "Current Deck", depth: 0 },
        { id: "is:due", label: "Due", depth: 0 },
        { id: "is:new", label: "New", depth: 0 },
        { id: "is:suspended", label: "Suspended", depth: 0 },
        { id: "is:buried", label: "Buried", depth: 0 },
        { id: "flag:1", label: "Red Flag", depth: 0 },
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

    function selectScope(scope: string): void {
        selectedScope = scope;
        query = scope;
        runSearch();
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
    <TopToolbar active="browse" />

    <div class="browser-topbar">
        <SearchInput
            class="flex-search"
            bind:value={query}
            placeholder="Search cards (e.g. deck:Default is:due)…"
            shortcutHint="/"
            on:submit={runSearch}
        />
        <button type="button" class="pill-btn" on:click={openSelectedCard}>Info</button>
        <button type="button" class="pill-btn primary" on:click={openSelectedCard}>
            Preview
        </button>
    </div>

    <div class="browser-body">
        <SplitPane ratio={0.22} minRatio={0.14} maxRatio={0.4}>
            <aside slot="start" class="sidebar-card" role="tree" aria-label="Browser filters">
                {#each sidebarItems as item (item.id)}
                    <TreeItem
                        label={item.label}
                        depth={item.depth}
                        active={selectedScope === item.id}
                        on:select={() => selectScope(item.id)}
                    />
                {/each}
            </aside>

            <section slot="end" class="table-card">
                {#if rows.length === 0}
                    <p class="empty-text">Enter a search query to browse cards.</p>
                {:else}
                    <table class="cards-table">
                        <thead>
                            <tr>
                                <th>Sort Field</th>
                                <th>Deck</th>
                                <th>Due</th>
                                <th>Note Type</th>
                                <th>Card</th>
                            </tr>
                        </thead>
                        <tbody>
                            {#each rows as row (row.id)}
                                <tr
                                    class:selected={selectedRowId === row.id}
                                    on:click={() => (selectedRowId = row.id)}
                                >
                                    <td>{row.sortField}</td>
                                    <td>{row.deck}</td>
                                    <td>{row.due}</td>
                                    <td>{row.notetype}</td>
                                    <td>{row.cardType}</td>
                                </tr>
                            {/each}
                        </tbody>
                    </table>
                {/if}
            </section>
        </SplitPane>
    </div>
</div>

<style lang="scss">
    .browser-shell {
        display: flex;
        flex-direction: column;
        height: 100vh;
    }

    .browser-topbar {
        display: flex;
        align-items: center;
        gap: 0.6rem;
        padding: 0.75rem 1rem 0.25rem;

        :global(.flex-search) {
            flex: 1;
        }
    }

    .browser-body {
        flex: 1;
        min-height: 0;
        padding: 0.5rem 1rem 1rem;
    }

    .sidebar-card,
    .table-card {
        height: 100%;
        box-sizing: border-box;
        background: var(--canvas-elevated);
        border: 1px solid var(--border-subtle);
        border-radius: var(--border-radius-medium, 16px);
        padding: 0.65rem;
        overflow: auto;
    }

    .cards-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.9rem;

        th,
        td {
            padding: 0.45rem 0.75rem;
            border-bottom: 1px solid var(--border-subtle);
            text-align: start;
            white-space: nowrap;
        }

        th {
            color: var(--fg-subtle);
            font-weight: 600;
            position: sticky;
            top: 0;
            background: var(--canvas-elevated);
        }

        tbody tr {
            cursor: pointer;

            &:hover {
                background: var(--canvas-inset);
            }

            &.selected {
                background: var(--highlight-bg);
                color: var(--highlight-fg);
            }
        }
    }

    .empty-text {
        text-align: center;
        color: var(--fg-subtle);
        padding: 3rem 1rem;
        margin: 0;
    }

    .pill-btn {
        appearance: none;
        border: 1px solid var(--border-subtle);
        background: var(--canvas-elevated);
        color: var(--fg);
        font-weight: 500;
        font-size: 0.875rem;
        padding: 0.4rem 1rem;
        border-radius: var(--border-radius-large, 9999px);
        cursor: pointer;

        &.primary {
            background: var(--button-primary-bg);
            border-color: transparent;
            color: #fff;
        }
    }
</style>
