<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { bridgeCommand } from "@tslib/bridgecommand";

    export let html = "";

    function save(): void {
        bridgeCommand(`htmlEditor:save:${html}`);
    }

    function close(): void {
        bridgeCommand("close");
    }
</script>

<main class="dialog-page">
    <section class="dialog-card">
        <h1>Edit HTML</h1>
        <textarea bind:value={html} spellcheck="false" rows="14"></textarea>
        <footer class="actions">
            <button type="button" class="pill-btn" on:click={close}>Close</button>
            <button type="button" class="pill-btn primary" on:click={save}>Save</button>
        </footer>
    </section>
</main>

<style lang="scss">
    .dialog-page { max-width: 720px; margin: 2rem auto; padding: 0 1rem; }
    .dialog-card {
        background: var(--canvas-elevated);
        border: 1px solid var(--border-subtle);
        border-radius: var(--border-radius-medium, 16px);
        padding: 1.5rem;
        display: flex;
        flex-direction: column;
        gap: 1rem;
        box-shadow: 0 8px 28px rgba(0, 0, 0, 0.08);
    }
    h1 { margin: 0; font-size: 1.25rem; font-weight: 600; }
    textarea {
        width: 100%;
        box-sizing: border-box;
        padding: 0.75rem;
        border-radius: var(--border-radius, 10px);
        border: 1px solid var(--border-subtle);
        background: var(--canvas-inset);
        color: var(--fg);
        font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
        font-size: 0.9rem;
    }
    .actions { display: flex; justify-content: flex-end; gap: 0.5rem; }
    .pill-btn {
        border: 1px solid var(--border-subtle);
        background: var(--canvas-inset);
        color: var(--fg);
        font-weight: 500;
        padding: 0.45rem 1.15rem;
        border-radius: var(--border-radius-large, 9999px);
        cursor: pointer;
        &.primary { background: var(--button-primary-bg); border-color: transparent; color: #fff; }
    }
</style>
