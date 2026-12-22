<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { bridgeCommand } from "@tslib/bridgecommand";

    export let report = "";
    let keepNotes = true;

    function deleteEmpty(): void {
        bridgeCommand(`emptyCards:delete:${keepNotes ? "1" : "0"}`);
    }
</script>

<main class="dialog-page">
    <section class="dialog-card">
        <h1>Empty Cards</h1>
        <div class="report-box">{report || "No empty cards detected."}</div>
        <label class="check-row"><input type="checkbox" bind:checked={keepNotes} /><span>Keep empty notes</span></label>
        <footer class="actions">
            <button type="button" class="pill-btn" on:click={() => bridgeCommand("close")}>Close</button>
            <button type="button" class="pill-btn primary" on:click={deleteEmpty}>Delete</button>
        </footer>
    </section>
</main>

<style lang="scss">
    .dialog-page { max-width: 560px; margin: 2.5rem auto; padding: 0 1rem; }
    .dialog-card { background: var(--canvas-elevated); border: 1px solid var(--border-subtle); border-radius: var(--border-radius-medium, 16px); padding: 1.5rem; display: flex; flex-direction: column; gap: 1rem; box-shadow: 0 8px 28px rgba(0, 0, 0, 0.08); }
    h1 { margin: 0; font-size: 1.25rem; font-weight: 600; }
    .report-box { white-space: pre-wrap; min-height: 180px; padding: 0.85rem; border-radius: var(--border-radius, 10px); background: var(--canvas-inset); border: 1px solid var(--border-subtle); color: var(--fg-subtle); }
    .check-row { display: inline-flex; align-items: center; gap: 0.5rem; }
    .actions { display: flex; justify-content: flex-end; gap: 0.5rem; }
    .pill-btn { border: 1px solid var(--border-subtle); background: var(--canvas-inset); color: var(--fg); font-weight: 500; padding: 0.45rem 1.15rem; border-radius: var(--border-radius-large, 9999px); cursor: pointer; &.primary { background: var(--button-primary-bg); border-color: transparent; color: #fff; } }
</style>
