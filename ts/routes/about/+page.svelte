<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { bridgeCommand } from "@tslib/bridgecommand";

    export let version = "26.11";
    export let debugInfo = "";

    let copied = false;

    async function copyDebugInfo(): Promise<void> {
        if (debugInfo && navigator.clipboard) {
            await navigator.clipboard.writeText(debugInfo);
            copied = true;
            setTimeout(() => (copied = false), 2000);
        } else {
            bridgeCommand("about:copyDebugInfo");
        }
    }
</script>

<main class="about-page">
    <section class="about-card">
        <div class="version-badge">Anki {version}</div>
        <h1 class="title">About Anki</h1>
        <p class="subtitle">
            Friendly, intelligent flashcards built with a Rust core and rounded Svelte UI.
        </p>

        <div class="links">
            <a class="link-pill" href="https://apps.ankiweb.net" target="_blank" rel="noreferrer">
                Website
            </a>
            <a class="link-pill" href="https://docs.ankiweb.net" target="_blank" rel="noreferrer">
                Manual
            </a>
            <a class="link-pill" href="https://forums.ankiweb.net" target="_blank" rel="noreferrer">
                Forums
            </a>
        </div>

        <button type="button" class="copy-btn" on:click={copyDebugInfo}>
            {copied ? "Copied!" : "Copy Debug Info"}
        </button>
    </section>
</main>

<style lang="scss">
    .about-page {
        max-width: 440px;
        margin: 3.5rem auto;
        padding: 0 1rem;
    }

    .about-card {
        background: var(--canvas-elevated);
        border: 1px solid var(--border-subtle);
        border-radius: var(--border-radius-medium, 16px);
        padding: 2.25rem 1.75rem;
        text-align: center;
        box-shadow:
            0 1px 3px rgba(0, 0, 0, 0.05),
            0 8px 28px rgba(0, 0, 0, 0.07);
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 1rem;
    }

    .version-badge {
        font-size: 0.82rem;
        font-weight: 600;
        padding: 0.25rem 0.75rem;
        border-radius: var(--border-radius-large, 9999px);
        background: var(--canvas-inset);
        border: 1px solid var(--border-subtle);
        color: var(--fg-subtle);
    }

    .title {
        margin: 0;
        font-size: 1.5rem;
        font-weight: 600;
    }

    .subtitle {
        margin: 0;
        color: var(--fg-subtle);
        font-size: 0.92rem;
        line-height: 1.5;
    }

    .links {
        display: flex;
        gap: 0.5rem;
        flex-wrap: wrap;
        justify-content: center;
        margin: 0.25rem 0;
    }

    .link-pill {
        text-decoration: none;
        color: var(--fg-link);
        font-size: 0.88rem;
        font-weight: 500;
        padding: 0.35rem 0.9rem;
        border-radius: var(--border-radius-large, 9999px);
        background: var(--canvas-inset);
        border: 1px solid var(--border-subtle);
    }

    .copy-btn {
        appearance: none;
        border: none;
        background: var(--button-primary-bg);
        color: #fff;
        font-weight: 600;
        font-size: 0.9rem;
        padding: 0.5rem 1.4rem;
        border-radius: var(--border-radius-large, 9999px);
        cursor: pointer;
    }
</style>
