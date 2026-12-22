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
    import { bridgeCommand } from "@tslib/bridgecommand";
    import { onMount } from "svelte";

    import AnswerBar, { type AnswerButtonItem } from "#lib/components/AnswerBar.svelte";
    import TopToolbar from "#lib/components/TopToolbar.svelte";

    const BUTTON_DEFS: Array<{ label: string; tone: AnswerButtonItem["tone"] }> = [
        { label: "Again", tone: "again" },
        { label: "Hard", tone: "hard" },
        { label: "Good", tone: "good" },
        { label: "Easy", tone: "easy" },
    ];

    function buildButtons(labels: string[] = []): AnswerButtonItem[] {
        return BUTTON_DEFS.map((def, i) => ({
            ease: i + 1,
            label: def.label,
            interval: labels[i] ?? "",
            tone: def.tone,
        }));
    }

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

    export let showAnswer = false;
    export let questionHtml = "";
    export let answerHtml = "";
    export let buttons: AnswerButtonItem[] = buildButtons();
    export let counts = { new: 0, learn: 0, review: 0 };

    let currentCard: QueuedCards_QueuedCard | null = null;
    let shownAtMillis = Date.now();
    let busy = false;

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
                questionHtml =
                    "<p class='placeholder'>Congratulations! You have finished this deck for now.</p>";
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
            buttons = buildButtons(labels?.vals);
            shownAtMillis = Date.now();
        } catch (err) {
            const msg = err instanceof Error ? err.message : String(err);
            questionHtml = `<p class='placeholder'>${msg}</p>`;
        } finally {
            busy = false;
        }
    }

    function onShowAnswer(): void {
        if (!currentCard) return;
        showAnswer = true;
    }

    async function onAnswer(event: CustomEvent<number>): Promise<void> {
        const card = currentCard?.card;
        const states = currentCard?.states;
        if (busy || !card || !states) return;
        const rating = (event.detail - 1) as CardAnswer_Rating;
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
            const msg = err instanceof Error ? err.message : String(err);
            answerHtml = `<p class='placeholder'>${msg}</p>`;
            busy = false;
        }
    }

    function onEdit(): void {
        bridgeCommand("edit");
    }

    function onMore(): void {
        bridgeCommand("more");
    }

    onMount(() => {
        loadNextCard();
    });
</script>

<div class="reviewer-shell">
    <TopToolbar active="decks" />

    <main class="card-stage">
        <div class="card-surface">
            {#if !showAnswer}
                <!-- eslint-disable-next-line svelte/no-at-html-tags -->
                <div class="card-content">{@html questionHtml || "<p class='placeholder'>Card question appears here</p>"}</div>
            {:else}
                <!-- eslint-disable-next-line svelte/no-at-html-tags -->
                <div class="card-content">{@html answerHtml || questionHtml || "<p class='placeholder'>Card answer appears here</p>"}</div>
            {/if}
        </div>
    </main>

    <AnswerBar
        {showAnswer}
        {buttons}
        on:showAnswer={onShowAnswer}
        on:answer={onAnswer}
    >
        <div slot="left" class="slot-group">
            <button type="button" class="ghost-pill" on:click={onEdit}>Edit</button>
        </div>
        <div slot="right" class="slot-group">
            <span class="counts" aria-label="Remaining cards">
                <span class="new-count">{counts.new}</span>
                <span class="learn-count">{counts.learn}</span>
                <span class="review-count">{counts.review}</span>
            </span>
            <button type="button" class="ghost-pill" on:click={onMore}>More</button>
        </div>
    </AnswerBar>
</div>

<style lang="scss">
    .reviewer-shell {
        display: flex;
        flex-direction: column;
        min-height: 100vh;
    }

    .card-stage {
        flex: 1;
        display: flex;
        align-items: center;
        justify-content: center;
        padding: 1.5rem 1rem;
    }

    .card-surface {
        width: 100%;
        max-width: 780px;
        min-height: 320px;
        background: var(--canvas-elevated);
        border: 1px solid var(--border-subtle);
        border-radius: var(--border-radius-medium, 16px);
        padding: 2rem;
        box-shadow:
            0 1px 3px rgba(0, 0, 0, 0.05),
            0 8px 28px rgba(0, 0, 0, 0.07);
    }

    .card-content {
        font-size: 1.15rem;
        line-height: 1.55;
        text-align: center;
    }

    :global(.placeholder) {
        color: var(--fg-subtle);
    }

    .slot-group {
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }

    .counts {
        display: inline-flex;
        gap: 0.5rem;
        font-weight: 600;
        font-size: 0.85rem;
        font-variant-numeric: tabular-nums;
        padding: 0.25rem 0.65rem;
        border-radius: var(--border-radius-large, 9999px);
        background: var(--canvas-inset);
        border: 1px solid var(--border-subtle);
    }

    .ghost-pill {
        appearance: none;
        border: 1px solid var(--border-subtle);
        background: transparent;
        color: var(--fg);
        font-size: 0.85rem;
        font-weight: 500;
        padding: 0.35rem 0.85rem;
        border-radius: var(--border-radius-large, 9999px);
        cursor: pointer;

        &:hover {
            background: var(--canvas-inset);
            border-color: var(--border);
        }
    }
</style>
