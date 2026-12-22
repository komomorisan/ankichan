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
    import { Button } from "@svar-ui/svelte-core";
    import { Toolbar } from "@svar-ui/svelte-toolbar";
    import type { IToolbarItem } from "@svar-ui/svelte-toolbar";
    import { onMount } from "svelte";

    import TopToolbar from "#lib/components/TopToolbar.svelte";

    let deckName = "Deck";
    let description = "";
    let newCount = 0;
    let learnCount = 0;
    let reviewCount = 0;
    let isFiltered = false;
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

    async function rebuildDeck(): Promise<void> {
        if (deckId === null) return;
        await rebuildFilteredDeck({ did: deckId });
        await loadOverview();
    }

    async function emptyDeck(): Promise<void> {
        if (deckId === null) return;
        await emptyFilteredDeck({ did: deckId });
        await loadOverview();
    }

    // Matches qt/aqt/overview.py _make_bottom_links.
    $: bottomItems = [
        { comp: "spacer" },
        {
            comp: "button",
            text: "Options",
            handler: () => {
                window.location.href =
                    deckId !== null ? `/deck-options/${deckId}` : "/deck-options";
            },
        },
        ...(isFiltered
            ? [
                  { comp: "button", text: "Rebuild", handler: rebuildDeck },
                  { comp: "button", text: "Empty", handler: emptyDeck },
              ]
            : [
                  {
                      comp: "button",
                      text: "Custom Study",
                      handler: () => (window.location.href = "/custom-study"),
                  },
              ]),
        { comp: "spacer" },
    ] satisfies IToolbarItem[];

    onMount(() => {
        loadOverview();
    });
</script>

<div class="page-shell">
    <TopToolbar active="decks" />

    <main class="overview-body">
        <h2>{deckName}</h2>

        {#if errorMessage}
            <p role="alert">{errorMessage}</p>
        {/if}

        <div class="overview-row">
            <table class="counts-table">
                <tbody>
                    <tr><td>New</td><td class="new-count">{newCount}</td></tr>
                    <tr><td>Learning</td><td class="learn-count">{learnCount}</td></tr>
                    <tr><td>To Review</td><td class="review-count">{reviewCount}</td></tr>
                </tbody>
            </table>

            <Button
                type="primary"
                onclick={() => (window.location.href = "/reviewer")}
            >
                Study Now
            </Button>
        </div>

        {#if description}
            <p class="deck-desc">{description}</p>
        {/if}
    </main>

    <Toolbar items={bottomItems} />
</div>

<style>
    .page-shell {
        height: 100%;
        display: flex;
        flex-direction: column;
    }

    .overview-body {
        flex: 1;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: flex-start;
        gap: 16px;
        padding: 30px 15px 15px;
    }

    .overview-row {
        width: 400px;
        max-width: 100%;
        display: flex;
        align-items: center;
        justify-content: space-around;
        gap: 16px;
    }

    .counts-table td {
        padding: 4px 10px;
    }

    .deck-desc {
        max-width: 480px;
        white-space: pre-wrap;
        color: var(--wx-color-font-alt);
    }
</style>
