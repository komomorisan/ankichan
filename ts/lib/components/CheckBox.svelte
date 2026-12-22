<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    export let value: boolean;
</script>

<label>
    <input type="checkbox" bind:checked={value} />
    <slot />
</label>

<style lang="scss">
    label {
        display: inline-flex;
        align-items: center;
        gap: 0.5rem;
        line-height: inherit;
        cursor: pointer;
    }

    input[type="checkbox"] {
        width: 1.1rem;
        height: 1.1rem;
        border-radius: 6px;
        cursor: pointer;
        transition:
            background-color var(--transition) ease,
            border-color var(--transition) ease,
            box-shadow var(--transition) ease;
    }
</style>
