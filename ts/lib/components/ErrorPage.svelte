<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { importDialogRequireClose } from "@generated/backend";
    import * as tr from "@generated/ftl";

    export let error: Error;

    async function closePage(): Promise<void> {
        await importDialogRequireClose({});
    }
</script>

<div class="error-box">
    <p class="error-text">{error.message}</p>
    <button class="btn btn-primary" on:click={closePage}>{tr.helpOk()}</button>
</div>

<style lang="scss">
    .error-box {
        background-color: var(--canvas-elevated, var(--window-bg));
        border: 1px solid var(--error-fg);
        color: var(--fg);
        padding: 1.5rem;
        border-radius: var(--border-radius-medium, 16px);
        max-width: 420px;
        margin: 1.5rem auto;
        text-align: center;
        box-shadow:
            0 2px 6px rgba(0, 0, 0, 0.06),
            0 10px 28px rgba(0, 0, 0, 0.1);
    }
    .error-text {
        color: var(--error-fg);
        font-weight: 600;
        margin-bottom: 0.75rem;
    }
</style>
