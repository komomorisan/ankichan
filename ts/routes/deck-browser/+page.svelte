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
    import {
        ChevronDown,
        ChevronRight,
        Download,
        Plus,
        Settings,
        Upload,
    } from "@lucide/svelte";
    import { bridgeCommand } from "@tslib/bridgecommand";
    import { onMount } from "svelte";

    import TopBar from "#lib/components/TopBar.svelte";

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
    let collapsedIds = new Set<string>();
    let studiedMessage = "";
    let loading = true;
    let errorMessage = "";

    function flattenTree(
        node: DeckTreeNode,
        out: DeckRow[],
        collapsed: Set<string>,
    ): void {
        const idStr = node.deckId.toString();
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

    function isHidden(deck: DeckRow, all: DeckRow[], collapsed: Set<string>): boolean {
        const parts = deck.name.split("::");
        for (let i = 1; i < parts.length; i++) {
            const prefix = parts.slice(0, i).join("::");
            const parent = all.find((d) => d.name === prefix);
            if (parent && collapsed.has(parent.id)) {
                return true;
            }
        }
        return false;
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

    $: visibleDecks = decks.filter((d) => !isHidden(d, decks, collapsedIds));

    onMount(() => {
        loadDecks();
    });
</script>

<div class="h-screen flex flex-col bg-surface-50-950 text-surface-950-50">
    <TopBar active="decks" />

    <main class="flex-1 overflow-auto flex flex-col items-center px-4 pt-8 pb-4">
        {#if errorMessage}
            <p role="alert" class="text-error-500 text-sm mb-3">{errorMessage}</p>
        {/if}

        <div class="table-wrap w-full max-w-[560px]">
            <table class="table table-hover">
                <thead>
                    <tr>
                        <th class="text-left">Deck</th>
                        <th class="!text-center w-[75px]">New</th>
                        <th class="!text-center w-[75px]">Learn</th>
                        <th class="!text-center w-[75px]">Due</th>
                        <th class="w-10" aria-label="Deck options"></th>
                    </tr>
                </thead>
                <tbody>
                    {#if loading}
                        <tr>
                            <td colspan="5" class="!text-center opacity-60">Loading…</td>
                        </tr>
                    {:else if visibleDecks.length === 0}
                        <tr>
                            <td colspan="5" class="!text-center opacity-60">No decks yet.</td>
                        </tr>
                    {:else}
                        {#each visibleDecks as deck (deck.id)}
                            <tr
                                class="cursor-pointer"
                                onclick={() => openDeck(deck.id)}
                            >
                                <td>
                                    <div
                                        class="flex items-center gap-1"
                                        style="padding-inline-start: {deck.depth * 20}px"
                                    >
                                        {#if deck.hasChildren}
                                            <button
                                                type="button"
                                                class="btn-icon btn-icon-sm hover:preset-tonal"
                                                aria-label={collapsedIds.has(deck.id)
                                                    ? "Expand deck"
                                                    : "Collapse deck"}
                                                onclick={(ev) => {
                                                    ev.stopPropagation();
                                                    toggleCollapse(deck.id);
                                                }}
                                            >
                                                {#if collapsedIds.has(deck.id)}
                                                    <ChevronRight size={14} />
                                                {:else}
                                                    <ChevronDown size={14} />
                                                {/if}
                                            </button>
                                        {:else}
                                            <span class="inline-block w-6"></span>
                                        {/if}
                                        <span class={deck.filtered ? "text-primary-500" : ""}>
                                            {deck.displayName}
                                        </span>
                                    </div>
                                </td>
                                <td class="!text-center tabular-nums text-primary-500">
                                    {deck.newCount}
                                </td>
                                <td class="!text-center tabular-nums text-error-500">
                                    {deck.learnCount}
                                </td>
                                <td class="!text-center tabular-nums text-success-500">
                                    {deck.reviewCount}
                                </td>
                                <td class="!text-right">
                                    <button
                                        type="button"
                                        class="btn-icon btn-icon-sm hover:preset-tonal"
                                        aria-label="Deck options"
                                        title="Deck options"
                                        onclick={(ev) => {
                                            ev.stopPropagation();
                                            window.location.href = `/deck-options/${deck.id}`;
                                        }}
                                    >
                                        <Settings size={15} />
                                    </button>
                                </td>
                            </tr>
                        {/each}
                    {/if}
                </tbody>
            </table>
        </div>

        {#if studiedMessage}
            <p class="my-8 text-center text-sm opacity-70">{studiedMessage}</p>
        {/if}
    </main>

    <footer class="flex items-center justify-center gap-3 px-4 py-3 border-t border-surface-200-800">
        <button
            type="button"
            class="btn-icon preset-outlined-surface-300-700"
            title="Get Decks"
            aria-label="Get Decks"
            onclick={() => bridgeCommand("shared")}
        >
            <Download size={18} />
        </button>
        <button
            type="button"
            class="btn-icon preset-outlined-surface-300-700"
            title="Create Deck"
            aria-label="Create Deck"
            onclick={createDeck}
        >
            <Plus size={18} />
        </button>
        <button
            type="button"
            class="btn-icon preset-outlined-surface-300-700"
            title="Import File"
            aria-label="Import File"
            onclick={() => (window.location.href = "/import-page")}
        >
            <Upload size={18} />
        </button>
    </footer>
</div>
