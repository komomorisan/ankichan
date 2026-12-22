<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import type { RenderedTemplateNode } from "@generated/anki/card_rendering_pb";
    import type { QueuedCards_QueuedCard } from "@generated/anki/scheduler_pb";
    import { CardAnswer_Rating } from "@generated/anki/scheduler_pb";
    import {
        answerCard,
        describeNextStates,
        getQueuedCards,
        renderExistingCard,
    } from "@generated/backend";
    import { Toolbar } from "@svar-ui/svelte-toolbar";
    import type { IToolbarItem } from "@svar-ui/svelte-toolbar";
    import { bridgeCommand } from "@tslib/bridgecommand";
    import { onMount } from "svelte";

    import TopToolbar from "#lib/components/TopToolbar.svelte";

    const RATING_LABELS = ["Again", "Hard", "Good", "Easy"] as const;

    let showAnswer = false;
    let questionHtml = "";
    let answerHtml = "";
    let intervals: string[] = [];
    let counts = { new: 0, learn: 0, review: 0 };
    let currentCard: QueuedCards_QueuedCard | null = null;
    let shownAtMillis = Date.now();
    let busy = false;

    function nodesToHtml(nodes: RenderedTemplateNode[]): string {
        return nodes
            .map((node) => {
                if (node.value.case === "text") return node.value.value;
                if (node.value.case === "replacement") {
                    return node.value.value.currentText;
                }
                return "";
            })
            .join("");
    }

    async function loadNextCard(): Promise<void> {
        busy = true;
        showAnswer = false;
        try {
            const queued = await getQueuedCards({
                fetchLimit: 1,
                intradayLearningOnly: false,
            });
            counts = {
                new: queued.newCount,
                learn: queued.learningCount,
                review: queued.reviewCount,
            };
            const first = queued.cards[0];
            if (!first?.card) {
                currentCard = null;
                questionHtml = "Congratulations! You have finished this deck for now.";
                answerHtml = "";
                return;
            }
            currentCard = first;
            const [rendered, labels] = await Promise.all([
                renderExistingCard({
                    cardId: first.card.id,
                    browser: false,
                    partialRender: false,
                }),
                first.states
                    ? describeNextStates(first.states, { alertOnError: false }).catch(
                          () => null,
                      )
                    : Promise.resolve(null),
            ]);
            questionHtml = nodesToHtml(rendered.questionNodes);
            answerHtml = nodesToHtml(rendered.answerNodes);
            intervals = labels?.vals ?? [];
            shownAtMillis = Date.now();
        } catch (err) {
            questionHtml = err instanceof Error ? err.message : String(err);
        } finally {
            busy = false;
        }
    }

    async function submitAnswer(rating: CardAnswer_Rating): Promise<void> {
        const card = currentCard?.card;
        const states = currentCard?.states;
        if (busy || !card || !states) return;
        const nextStates = [states.again, states.hard, states.good, states.easy];
        const newState = nextStates[rating] ?? states.good;
        const nowMillis = Date.now();
        const elapsed = Math.max(0, Math.min(60000, nowMillis - shownAtMillis));
        busy = true;
        try {
            await answerCard({
                cardId: card.id,
                currentState: states.current,
                newState,
                rating,
                answeredAtMillis: BigInt(nowMillis),
                millisecondsTaken: elapsed,
            });
            await loadNextCard();
        } catch (err) {
            answerHtml = err instanceof Error ? err.message : String(err);
            busy = false;
        }
    }

    $: bottomItems = [
        { comp: "button", text: "Edit", handler: () => bridgeCommand("edit") },
        { comp: "spacer" },
        ...(showAnswer
            ? RATING_LABELS.map((label, i) => ({
                  comp: "button",
                  text: intervals[i] ? `${label} (${intervals[i]})` : label,
                  type: i === 2 ? "primary" : i === 0 ? "danger" : undefined,
                  disabled: busy || !currentCard,
                  handler: () => submitAnswer(i as CardAnswer_Rating),
              }))
            : [
                  {
                      comp: "button",
                      text: "Show Answer",
                      type: "primary",
                      disabled: busy || !currentCard,
                      handler: () => (showAnswer = true),
                  },
              ]),
        { comp: "spacer" },
        {
            comp: "label",
            text: `${counts.new}  ${counts.learn}  ${counts.review}`,
        },
        { comp: "button", text: "More", handler: () => bridgeCommand("more") },
    ] satisfies IToolbarItem[];

    onMount(() => {
        loadNextCard();
    });
</script>

<div class="page-shell">
    <TopToolbar active="decks" />

    <main class="card-stage">
        {#if !showAnswer}
            <!-- eslint-disable-next-line svelte/no-at-html-tags -->
            <div class="card-content">{@html questionHtml}</div>
        {:else}
            <!-- eslint-disable-next-line svelte/no-at-html-tags -->
            <div class="card-content">{@html answerHtml || questionHtml}</div>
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

    .card-stage {
        flex: 1;
        overflow: auto;
        padding: 24px;
        text-align: center;
    }

    .card-content {
        max-width: 720px;
        margin: 0 auto;
        font-size: 1.15rem;
        line-height: 1.5;
    }
</style>
