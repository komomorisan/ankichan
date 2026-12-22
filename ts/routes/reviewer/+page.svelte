<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { bridgeCommand } from "@tslib/bridgecommand";

    import AnswerBar, { type AnswerButtonItem } from "#lib/components/AnswerBar.svelte";
    import TopToolbar from "#lib/components/TopToolbar.svelte";

    export let showAnswer = false;
    export let questionHtml = "";
    export let answerHtml = "";
    export let buttons: AnswerButtonItem[] = [
        { ease: 1, label: "Again", interval: "<1m", tone: "again" },
        { ease: 2, label: "Hard", interval: "6m", tone: "hard" },
        { ease: 3, label: "Good", interval: "10m", tone: "good" },
        { ease: 4, label: "Easy", interval: "4d", tone: "easy" },
    ];
    export let counts = { new: 0, learn: 0, review: 0 };

    function onShowAnswer(): void {
        showAnswer = true;
        bridgeCommand("ans");
    }

    function onAnswer(event: CustomEvent<number>): void {
        bridgeCommand(`ease${event.detail}`);
    }

    function onEdit(): void {
        bridgeCommand("edit");
    }

    function onMore(): void {
        bridgeCommand("more");
    }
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
