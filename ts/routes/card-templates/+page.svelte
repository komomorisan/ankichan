<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { bridgeCommand } from "@tslib/bridgecommand";

    import SplitPane from "#lib/components/SplitPane.svelte";
    import TabBar from "#lib/components/TabBar.svelte";

    let activeTab = "front";
    export let front = "{{Front}}";
    export let back = "{{FrontSide}}\n\n<hr id=answer>\n\n{{Back}}";
    export let css = ".card {\n  font-family: arial;\n  font-size: 20px;\n  text-align: center;\n}";

    const tabs = [
        { id: "front", label: "Front Template" },
        { id: "back", label: "Back Template" },
        { id: "styling", label: "Styling" },
    ];

    function save(): void {
        bridgeCommand(`templates:save:${JSON.stringify({ front, back, css })}`);
    }
</script>

<div class="templates-shell">
    <header class="topbar">
        <TabBar {tabs} bind:active={activeTab} />
        <button type="button" class="pill-btn primary" on:click={save}>Save</button>
    </header>

    <div class="body">
        <SplitPane ratio={0.5} minRatio={0.25} maxRatio={0.75}>
            <section slot="start" class="pane-card">
                {#if activeTab === "front"}
                    <textarea bind:value={front} spellcheck="false"></textarea>
                {:else if activeTab === "back"}
                    <textarea bind:value={back} spellcheck="false"></textarea>
                {:else}
                    <textarea bind:value={css} spellcheck="false"></textarea>
                {/if}
            </section>
            <section slot="end" class="pane-card preview">
                <span class="preview-label">Live Preview</span>
                <pre>{activeTab === "back" ? back : front}</pre>
            </section>
        </SplitPane>
    </div>
</div>

<style lang="scss">
    .templates-shell { display: flex; flex-direction: column; height: 100vh; }
    .topbar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0.75rem 1rem;
        border-bottom: 1px solid var(--border-subtle);
    }
    .body { flex: 1; min-height: 0; padding: 0.75rem 1rem 1rem; }
    .pane-card {
        height: 100%;
        box-sizing: border-box;
        background: var(--canvas-elevated);
        border: 1px solid var(--border-subtle);
        border-radius: var(--border-radius-medium, 16px);
        padding: 0.75rem;
        display: flex;
        flex-direction: column;
    }
    textarea {
        flex: 1;
        width: 100%;
        box-sizing: border-box;
        resize: none;
        border: none;
        background: transparent;
        color: var(--fg);
        font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
        font-size: 0.9rem;
        line-height: 1.5;
        outline: none;
    }
    .preview-label {
        font-size: 0.78rem;
        font-weight: 600;
        color: var(--fg-subtle);
        margin-bottom: 0.5rem;
    }
    pre { margin: 0; white-space: pre-wrap; font-family: inherit; }
    .pill-btn {
        border: none;
        padding: 0.45rem 1.25rem;
        border-radius: var(--border-radius-large, 9999px);
        font-weight: 600;
        cursor: pointer;
        &.primary { background: var(--button-primary-bg); color: #fff; }
    }
</style>
