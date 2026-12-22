<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { bridgeCommand } from "@tslib/bridgecommand";

    let code = "";

    function install(): void {
        if (code.trim()) {
            bridgeCommand(`addons:installCode:${code.trim()}`);
        }
    }
</script>

<main class="dialog-page">
    <section class="dialog-card">
        <h1>Get Add-ons</h1>
        <p class="hint">Enter an AnkiWeb add-on code to install.</p>
        <input type="text" bind:value={code} placeholder="e.g. 2055492159" on:keydown={(e) => e.key === "Enter" && install()} />
        <footer class="actions">
            <button type="button" class="pill-btn" on:click={() => bridgeCommand("close")}>Cancel</button>
            <button type="button" class="pill-btn primary" on:click={install}>OK</button>
        </footer>
    </section>
</main>

<style lang="scss">
    .dialog-page { max-width: 440px; margin: 3rem auto; padding: 0 1rem; }
    .dialog-card { background: var(--canvas-elevated); border: 1px solid var(--border-subtle); border-radius: var(--border-radius-medium, 16px); padding: 1.5rem; display: flex; flex-direction: column; gap: 0.9rem; box-shadow: 0 8px 28px rgba(0, 0, 0, 0.08); }
    h1 { margin: 0; font-size: 1.25rem; font-weight: 600; }
    .hint { margin: 0; color: var(--fg-subtle); font-size: 0.9rem; }
    input { padding: 0.5rem 0.8rem; border-radius: var(--border-radius, 10px); border: 1px solid var(--border-subtle); background: var(--canvas-inset); color: var(--fg); }
    .actions { display: flex; justify-content: flex-end; gap: 0.5rem; }
    .pill-btn { border: 1px solid var(--border-subtle); background: var(--canvas-inset); color: var(--fg); font-weight: 500; padding: 0.45rem 1.15rem; border-radius: var(--border-radius-large, 9999px); cursor: pointer; &.primary { background: var(--button-primary-bg); border-color: transparent; color: #fff; } }
</style>
