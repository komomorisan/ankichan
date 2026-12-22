<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import type { DeckTreeNode } from "@generated/anki/decks_pb";
    import { SetDeckCollapsedRequest_Scope } from "@generated/anki/decks_pb";
    import {
        addDeck,
        deckTree,
        newDeck,
        setCurrentDeck,
        setDeckCollapsed,
        studiedToday,
    } from "@generated/backend";
    import { bridgeCommand } from "@tslib/bridgecommand";
    import { onMount } from "svelte";

    import TopToolbar from "#lib/components/TopToolbar.svelte";

    interface DeckRow {
        id: string;
        name: string;
        displayName: string;
        depth: number;
        newCount: number;
        learnCount: number;
        reviewCount: number;
        filtered: boolean;
        hasChildren: boolean;
    }

    let decks: DeckRow[] = [];
    let studiedMessage = "";
    let loading = true;
    let errorMessage = "";
    let collapsedIds = new Set<string>();

    function flattenTree(
        node: DeckTreeNode,
        out: DeckRow[],
        collapsed: Set<string>,
    ): void {
        const idStr = node.deckId.toString();
        // Root DeckTreeNode has deckId 0 and empty name.
        if (node.name && idStr !== "0") {
            const parts = node.name.split("::");
            if (node.collapsed) {
                collapsed.add(idStr);
            }
            out.push({
                id: idStr,
                name: node.name,
                displayName: parts[parts.length - 1],
                depth: Math.max(0, node.level - 1),
                newCount: node.newCount,
                learnCount: node.learnCount,
                reviewCount: node.reviewCount,
                filtered: node.filtered,
                hasChildren: node.children.length > 0,
            });
        }
        for (const child of node.children) {
            flattenTree(child, out, collapsed);
        }
    }

    async function loadDecks(): Promise<void> {
        loading = true;
        errorMessage = "";
        try {
            const now = BigInt(Math.floor(Date.now() / 1000));
            const [tree, studied] = await Promise.all([
                deckTree({ now }),
                studiedToday({}, { alertOnError: false }).catch(() => null),
            ]);
            const nextCollapsed = new Set<string>();
            const nextDecks: DeckRow[] = [];
            flattenTree(tree, nextDecks, nextCollapsed);
            decks = nextDecks;
            collapsedIds = nextCollapsed;
            studiedMessage = studied?.val ?? "";
        } catch (err) {
            errorMessage = err instanceof Error ? err.message : String(err);
        } finally {
            loading = false;
        }
    }

    async function toggleCollapse(id: string): Promise<void> {
        const collapsed = !collapsedIds.has(id);
        if (collapsed) {
            collapsedIds.add(id);
        } else {
            collapsedIds.delete(id);
        }
        collapsedIds = new Set(collapsedIds);
        try {
            await setDeckCollapsed({
                deckId: BigInt(id),
                collapsed,
                scope: SetDeckCollapsedRequest_Scope.REVIEWER,
            });
        } catch (err) {
            errorMessage = err instanceof Error ? err.message : String(err);
        }
    }

    async function openDeck(id: string): Promise<void> {
        try {
            await setCurrentDeck({ did: BigInt(id) });
            window.location.href = "/overview";
        } catch {
            bridgeCommand(`open:${id}`);
        }
    }

    function openOptions(id: string): void {
        window.location.href = `/deck-options/${id}`;
    }

    async function createDeck(): Promise<void> {
        const name = window.prompt("New deck name:")?.trim();
        if (!name) return;
        try {
            const deck = await newDeck({});
            deck.name = name;
            await addDeck(deck);
            await loadDecks();
        } catch (err) {
            errorMessage = err instanceof Error ? err.message : String(err);
        }
    }

    function importFile(): void {
        window.location.href = "/import-page";
    }

    function getShared(): void {
        bridgeCommand("shared");
    }

    function isHidden(deck: DeckRow, all: DeckRow[]): boolean {
        const parts = deck.name.split("::");
        for (let i = 1; i < parts.length; i++) {
            const prefix = parts.slice(0, i).join("::");
            const parent = all.find((d) => d.name === prefix);
            if (parent && collapsedIds.has(parent.id)) {
                return true;
            }
        }
        return false;
    }

    onMount(() => {
        loadDecks();
    });

    $: visibleDecks = decks.filter((d) => !isHidden(d, decks));
</script>

<TopToolbar active="decks" />

<main class="deck-browser-page">
    <section class="deck-card">
        <div class="deck-header">
            <span class="col-name">Deck</span>
            <span class="col-count">New</span>
            <span class="col-count">Learn</span>
            <span class="col-count">Due</span>
            <span class="col-opts" aria-hidden="true"></span>
        </div>

        {#if loading}
            <p class="status-text">Loading decks…</p>
        {:else if errorMessage}
            <p class="status-text error">{errorMessage}</p>
        {:else if visibleDecks.length === 0}
            <p class="status-text">No decks yet.</p>
        {:else}
            <ul class="deck-list" role="tree">
                {#each visibleDecks as deck (deck.id)}
                    <li
                        class="deck-row"
                        class:filtered={deck.filtered}
                        style:--depth={deck.depth}
                        role="treeitem"
                        aria-selected="false"
                        aria-expanded={deck.hasChildren ? !collapsedIds.has(deck.id) : undefined}
                    >
                        <div class="col-name name-cell">
                            {#if deck.hasChildren}
                                <button
                                    type="button"
                                    class="collapse-btn"
                                    aria-label={collapsedIds.has(deck.id) ? "Expand deck" : "Collapse deck"}
                                    on:click|stopPropagation={() => toggleCollapse(deck.id)}
                                >
                                    {collapsedIds.has(deck.id) ? "▸" : "▾"}
                                </button>
                            {:else}
                                <span class="collapse-spacer"></span>
                            {/if}
                            <button
                                type="button"
                                class="deck-link"
                                on:click={() => openDeck(deck.id)}
                            >
                                {deck.displayName}
                            </button>
                        </div>

                        <span class="col-count new-count">{deck.newCount}</span>
                        <span class="col-count learn-count">{deck.learnCount}</span>
                        <span class="col-count review-count">{deck.reviewCount}</span>

                        <button
                            type="button"
                            class="opts-btn"
                            title="Deck options"
                            aria-label="Deck options"
                            on:click|stopPropagation={() => openOptions(deck.id)}
                        >
                            ⚙
                        </button>
                    </li>
                {/each}
            </ul>
        {/if}
    </section>

    {#if studiedMessage}
        <p class="status-text studied-today">{studiedMessage}</p>
    {/if}

    <footer class="bottom-actions">
        <button type="button" class="action-pill" on:click={getShared}>Get Shared</button>
        <button type="button" class="action-pill" on:click={createDeck}>Create Deck</button>
        <button type="button" class="action-pill" on:click={importFile}>Import File</button>
    </footer>
</main>

<style lang="scss">
    .deck-browser-page {
        max-width: 760px;
        margin: 1.5rem auto 2.5rem;
        padding: 0 1rem;
        display: flex;
        flex-direction: column;
        gap: 1.25rem;
    }

    .deck-card {
        background: var(--canvas-elevated);
        border: 1px solid var(--border-subtle);
        border-radius: var(--border-radius-medium, 16px);
        padding: 0.75rem;
        box-shadow:
            0 1px 2px rgba(0, 0, 0, 0.04),
            0 4px 16px rgba(0, 0, 0, 0.06);
    }

    .deck-header,
    .deck-row {
        display: grid;
        grid-template-columns: 1fr 4.5rem 4.5rem 4.5rem 2.25rem;
        align-items: center;
        gap: 0.25rem;
        padding: 0.45rem 0.75rem;
    }

    .deck-header {
        font-size: 0.85rem;
        font-weight: 600;
        color: var(--fg-subtle);
        border-bottom: 1px solid var(--border-subtle);
        margin-bottom: 0.25rem;
    }

    .deck-list {
        list-style: none;
        margin: 0;
        padding: 0;
    }

    .deck-row {
        border-radius: var(--border-radius, 10px);
        transition: background-color var(--transition, 180ms) ease;

        &:hover {
            background: var(--canvas-inset);

            .opts-btn {
                opacity: 1;
            }
        }
    }

    .name-cell {
        display: flex;
        align-items: center;
        gap: 0.25rem;
        padding-inline-start: calc(var(--depth, 0) * 1.25rem);
        min-width: 0;
    }

    .collapse-btn,
    .opts-btn {
        appearance: none;
        border: none;
        background: transparent;
        color: var(--fg-subtle);
        border-radius: 8px;
        width: 1.75rem;
        height: 1.75rem;
        cursor: pointer;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        transition:
            background-color var(--transition, 180ms) ease,
            color var(--transition, 180ms) ease,
            opacity var(--transition, 180ms) ease;

        &:hover {
            background: var(--border-subtle);
            color: var(--fg);
        }
    }

    .opts-btn {
        opacity: 0.35;
    }

    .collapse-spacer {
        width: 1.75rem;
        flex-shrink: 0;
    }

    .deck-link {
        appearance: none;
        border: none;
        background: transparent;
        color: var(--fg);
        font-weight: 500;
        font-size: 0.95rem;
        text-align: start;
        cursor: pointer;
        padding: 0.15rem 0.25rem;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;

        &:hover {
            color: var(--fg-link);
        }
    }

    .deck-row.filtered .deck-link {
        color: var(--fg-link);
    }

    .col-count {
        text-align: center;
        font-variant-numeric: tabular-nums;
        font-weight: 600;
    }

    .status-text {
        text-align: center;
        color: var(--fg-subtle);
        padding: 1.5rem 0;
        margin: 0;

        &.error {
            color: var(--fg-danger, #c62828);
        }
    }

    .bottom-actions {
        display: flex;
        justify-content: center;
        flex-wrap: wrap;
        gap: 0.65rem;
    }

    .action-pill {
        appearance: none;
        border: 1px solid var(--border-subtle);
        background: var(--canvas-elevated);
        color: var(--fg);
        font-weight: 500;
        font-size: 0.9rem;
        padding: 0.45rem 1.1rem;
        border-radius: var(--border-radius-large, 9999px);
        cursor: pointer;
        transition:
            background-color var(--transition, 180ms) ease,
            border-color var(--transition, 180ms) ease,
            transform 120ms ease;

        &:hover {
            background: var(--canvas-inset);
            border-color: var(--border);
        }

        &:active {
            transform: scale(0.97);
        }
    }
</style>
