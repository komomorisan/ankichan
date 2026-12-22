<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import type { DeckTreeNode } from "@generated/anki/decks_pb";
    import {
        congratsInfo,
        deckTree,
        emptyFilteredDeck,
        getCurrentDeck,
        rebuildFilteredDeck,
    } from "@generated/backend";
    import { onMount } from "svelte";

    import TopToolbar from "#lib/components/TopToolbar.svelte";

    export let deckName = "Deck";
    export let description = "";
    export let newCount = 0;
    export let learnCount = 0;
    export let reviewCount = 0;
    export let isFiltered = false;

    let deckId: bigint | null = null;
    let errorMessage = "";

    function findNode(node: DeckTreeNode, targetId: bigint): DeckTreeNode | null {
        if (node.deckId === targetId) return node;
        for (const child of node.children) {
            const found = findNode(child, targetId);
            if (found) return found;
        }
        return null;
    }

    async function loadOverview(): Promise<void> {
        errorMessage = "";
        try {
            const now = BigInt(Math.floor(Date.now() / 1000));
            const [deck, tree, info] = await Promise.all([
                getCurrentDeck({}),
                deckTree({ now }),
                congratsInfo({}, { alertOnError: false }).catch(() => null),
            ]);
            deckId = deck.id;
            deckName = deck.name || deckName;
            isFiltered = deck.kind.case === "filtered";
            const node = findNode(tree, deck.id);
            if (node) {
                newCount = node.newCount;
                learnCount = node.learnCount;
                reviewCount = node.reviewCount;
                isFiltered = isFiltered || node.filtered;
            }
            const normalDesc =
                deck.kind.case === "normal" ? deck.kind.value.description : "";
            description = normalDesc || info?.deckDescription || "";
        } catch (err) {
            errorMessage = err instanceof Error ? err.message : String(err);
        }
    }

    function studyNow(): void {
        window.location.href = "/reviewer";
    }

    function openOptions(): void {
        window.location.href =
            deckId !== null ? `/deck-options/${deckId}` : "/deck-options";
    }

    function openCustomStudy(): void {
        window.location.href = "/custom-study";
    }

    async function rebuildDeck(): Promise<void> {
        if (deckId === null) return;
        try {
            await rebuildFilteredDeck({ did: deckId });
            await loadOverview();
        } catch (err) {
            errorMessage = err instanceof Error ? err.message : String(err);
        }
    }

    async function emptyDeck(): Promise<void> {
        if (deckId === null) return;
        try {
            await emptyFilteredDeck({ did: deckId });
            await loadOverview();
        } catch (err) {
            errorMessage = err instanceof Error ? err.message : String(err);
        }
    }

    onMount(() => {
        loadOverview();
    });
</script>

<TopToolbar active="decks" />

<main class="overview-page">
    <section class="overview-card">
        <h1 class="deck-title">{deckName}</h1>

        <div class="stats-grid">
            <div class="stat-pill">
                <span class="stat-label">New</span>
                <span class="stat-value new-count">{newCount}</span>
            </div>
            <div class="stat-pill">
                <span class="stat-label">Learning</span>
                <span class="stat-value learn-count">{learnCount}</span>
            </div>
            <div class="stat-pill">
                <span class="stat-label">To Review</span>
                <span class="stat-value review-count">{reviewCount}</span>
            </div>
        </div>

        <div class="cta-row">
            <button type="button" class="study-btn" on:click={studyNow}>
                Study Now
            </button>
        </div>

        <div class="secondary-actions">
            <button type="button" class="ghost-pill" on:click={openOptions}>Options</button>
            {#if isFiltered}
                <button type="button" class="ghost-pill" on:click={rebuildDeck}>Rebuild</button>
                <button type="button" class="ghost-pill" on:click={emptyDeck}>Empty</button>
            {:else}
                <button type="button" class="ghost-pill" on:click={openCustomStudy}>Custom Study</button>
            {/if}
        </div>

        {#if description}
            <div class="description-box">
                {description}
            </div>
        {/if}

        {#if errorMessage}
            <p class="description-box" role="alert">{errorMessage}</p>
        {/if}
    </section>
</main>

<style lang="scss">
    .overview-page {
        max-width: 620px;
        margin: 2.5rem auto;
        padding: 0 1rem;
    }

    .overview-card {
        background: var(--canvas-elevated);
        border: 1px solid var(--border-subtle);
        border-radius: var(--border-radius-medium, 16px);
        padding: 2rem 1.75rem;
        text-align: center;
        box-shadow:
            0 1px 3px rgba(0, 0, 0, 0.05),
            0 8px 28px rgba(0, 0, 0, 0.07);
        display: flex;
        flex-direction: column;
        gap: 1.5rem;
    }

    .deck-title {
        margin: 0;
        font-size: 1.5rem;
        font-weight: 600;
        color: var(--fg);
    }

    .stats-grid {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 0.75rem;
    }

    .stat-pill {
        background: var(--canvas-inset);
        border: 1px solid var(--border-subtle);
        border-radius: var(--border-radius, 10px);
        padding: 0.85rem 0.5rem;
        display: flex;
        flex-direction: column;
        gap: 0.25rem;
    }

    .stat-label {
        font-size: 0.8rem;
        color: var(--fg-subtle);
        font-weight: 500;
    }

    .stat-value {
        font-size: 1.4rem;
        font-weight: 700;
        font-variant-numeric: tabular-nums;
    }

    .study-btn {
        appearance: none;
        border: none;
        background: var(--button-primary-bg);
        color: #fff;
        font-size: 1rem;
        font-weight: 600;
        padding: 0.65rem 2.25rem;
        border-radius: var(--border-radius-large, 9999px);
        cursor: pointer;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.14);
        transition:
            filter var(--transition, 180ms) ease,
            transform 120ms ease;

        &:hover {
            filter: brightness(1.06);
        }

        &:active {
            transform: scale(0.97);
        }
    }

    .secondary-actions {
        display: flex;
        justify-content: center;
        flex-wrap: wrap;
        gap: 0.5rem;
    }

    .ghost-pill {
        appearance: none;
        border: 1px solid var(--border-subtle);
        background: transparent;
        color: var(--fg);
        font-size: 0.875rem;
        font-weight: 500;
        padding: 0.4rem 1rem;
        border-radius: var(--border-radius-large, 9999px);
        cursor: pointer;
        transition:
            background-color var(--transition, 180ms) ease,
            border-color var(--transition, 180ms) ease;

        &:hover {
            background: var(--canvas-inset);
            border-color: var(--border);
        }
    }

    .description-box {
        text-align: start;
        white-space: pre-wrap;
        background: var(--canvas-inset);
        border: 1px solid var(--border-subtle);
        border-radius: var(--border-radius, 10px);
        padding: 1rem;
        color: var(--fg-subtle);
        font-size: 0.92rem;
    }
</style>
