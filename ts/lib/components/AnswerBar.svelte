<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { createEventDispatcher } from "svelte";

    export interface AnswerButtonItem {
        ease: number;
        label: string;
        interval?: string;
        tone?: "again" | "hard" | "good" | "easy";
    }

    export let showAnswer = false;
    export let showAnswerLabel = "Show Answer";
    export let buttons: AnswerButtonItem[] = [
        { ease: 1, label: "Again", tone: "again" },
        { ease: 2, label: "Hard", tone: "hard" },
        { ease: 3, label: "Good", tone: "good" },
        { ease: 4, label: "Easy", tone: "easy" },
    ];
    export let disabled = false;

    const dispatch = createEventDispatcher<{ showAnswer: void; answer: number }>();
</script>

<footer class="answer-bar-shell">
    <div class="left-slot">
        <slot name="left" />
    </div>

    <div class="center-pill">
        {#if !showAnswer}
            <button
                type="button"
                class="show-answer-btn"
                {disabled}
                on:click={() => dispatch("showAnswer")}
            >
                {showAnswerLabel}
            </button>
        {:else}
            <div class="ease-row" role="group" aria-label="Answer options">
                {#each buttons as btn (btn.ease)}
                    <div class="ease-col">
                        {#if btn.interval}
                            <span class="interval-label">{btn.interval}</span>
                        {/if}
                        <button
                            type="button"
                            class="ease-btn {btn.tone ?? ''}"
                            {disabled}
                            on:click={() => dispatch("answer", btn.ease)}
                        >
                            {btn.label}
                        </button>
                    </div>
                {/each}
            </div>
        {/if}
    </div>

    <div class="right-slot">
        <slot name="right" />
    </div>
</footer>

<style lang="scss">
    .answer-bar-shell {
        display: grid;
        grid-template-columns: 1fr auto 1fr;
        align-items: end;
        padding: 0.65rem 1rem 0.9rem;
        border-top: 1px solid var(--border-subtle);
        background: color-mix(in srgb, var(--canvas) 84%, transparent);
        backdrop-filter: blur(var(--blur, 20px));
        -webkit-backdrop-filter: blur(var(--blur, 20px));
        user-select: none;
    }

    .left-slot {
        justify-self: start;
        display: flex;
        align-items: center;
        gap: 0.35rem;
    }

    .right-slot {
        justify-self: end;
        display: flex;
        align-items: center;
        gap: 0.35rem;
    }

    .center-pill {
        justify-self: center;
        display: flex;
        align-items: center;
    }

    .ease-row {
        display: flex;
        align-items: end;
        gap: 0.55rem;
    }

    .ease-col {
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 0.2rem;
    }

    .interval-label {
        font-size: 0.76rem;
        color: var(--fg-subtle);
        font-variant-numeric: tabular-nums;
        white-space: nowrap;
    }

    .show-answer-btn,
    .ease-btn {
        appearance: none;
        border: 1px solid var(--border-subtle);
        background: var(--canvas-elevated);
        color: var(--fg);
        font-weight: 600;
        font-size: 0.92rem;
        min-width: 4.5rem;
        padding: 0.5rem 1.15rem;
        border-radius: var(--border-radius-large, 9999px);
        cursor: pointer;
        box-shadow: 0 1px 4px rgba(0, 0, 0, 0.08);
        transition:
            background-color var(--transition, 180ms) ease,
            border-color var(--transition, 180ms) ease,
            transform 120ms ease;

        &:hover:not(:disabled) {
            background: var(--canvas-inset);
            border-color: var(--border);
        }

        &:active:not(:disabled) {
            transform: scale(0.96);
        }

        &:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
    }

    .show-answer-btn {
        background: var(--button-primary-bg);
        border-color: transparent;
        color: #fff;
        padding: 0.55rem 2rem;

        &:hover:not(:disabled) {
            background: var(--button-primary-bg);
            filter: brightness(1.06);
        }
    }

    .ease-btn.again {
        color: #d32f2f;
    }

    .ease-btn.hard {
        color: #b26a00;
    }

    .ease-btn.good {
        color: #2e7d32;
    }

    .ease-btn.easy {
        color: var(--fg-link);
    }
</style>
