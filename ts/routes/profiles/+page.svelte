<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { bridgeCommand } from "@tslib/bridgecommand";

    export let profiles: string[] = ["User 1"];
    let selected = profiles[0] ?? "";

    function openProfile(name = selected): void {
        if (name) {
            bridgeCommand(`profile:open:${name}`);
        }
    }

    function addProfile(): void {
        bridgeCommand("profile:add");
    }

    function renameProfile(): void {
        if (selected) {
            bridgeCommand(`profile:rename:${selected}`);
        }
    }

    function deleteProfile(): void {
        if (selected) {
            bridgeCommand(`profile:delete:${selected}`);
        }
    }
</script>

<main class="profiles-page">
    <section class="profiles-card">
        <h1 class="title">Profiles</h1>

        <ul class="profile-list" role="listbox">
            {#each profiles as name (name)}
                <li>
                    <button
                        type="button"
                        class="profile-row"
                        class:selected={selected === name}
                        on:click={() => (selected = name)}
                        on:dblclick={() => openProfile(name)}
                    >
                        {name}
                    </button>
                </li>
            {/each}
        </ul>

        <div class="actions">
            <button type="button" class="pill-btn primary" on:click={() => openProfile()}>
                Open
            </button>
            <button type="button" class="pill-btn" on:click={addProfile}>Add</button>
            <button type="button" class="pill-btn" on:click={renameProfile}>Rename</button>
            <button type="button" class="pill-btn danger" on:click={deleteProfile}>Delete</button>
        </div>
    </section>
</main>

<style lang="scss">
    .profiles-page {
        max-width: 480px;
        margin: 3rem auto;
        padding: 0 1rem;
    }

    .profiles-card {
        background: var(--canvas-elevated);
        border: 1px solid var(--border-subtle);
        border-radius: var(--border-radius-medium, 16px);
        padding: 1.5rem;
        box-shadow:
            0 1px 3px rgba(0, 0, 0, 0.05),
            0 8px 28px rgba(0, 0, 0, 0.07);
        display: flex;
        flex-direction: column;
        gap: 1rem;
    }

    .title {
        margin: 0;
        font-size: 1.25rem;
        font-weight: 600;
    }

    .profile-list {
        list-style: none;
        margin: 0;
        padding: 0.35rem;
        background: var(--canvas-inset);
        border: 1px solid var(--border-subtle);
        border-radius: var(--border-radius, 10px);
        display: flex;
        flex-direction: column;
        gap: 2px;
    }

    .profile-row {
        width: 100%;
        border: none;
        background: transparent;
        color: var(--fg);
        text-align: start;
        padding: 0.55rem 0.85rem;
        border-radius: 8px;
        cursor: pointer;
        font-weight: 500;
        transition: background-color var(--transition, 180ms) ease;

        &:hover {
            background: var(--border-subtle);
        }

        &.selected {
            background: var(--highlight-bg);
            color: var(--highlight-fg);
        }
    }

    .actions {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
        justify-content: flex-end;
    }

    .pill-btn {
        appearance: none;
        border: 1px solid var(--border-subtle);
        background: var(--canvas-inset);
        color: var(--fg);
        font-weight: 500;
        font-size: 0.875rem;
        padding: 0.45rem 1.05rem;
        border-radius: var(--border-radius-large, 9999px);
        cursor: pointer;

        &.primary {
            background: var(--button-primary-bg);
            border-color: transparent;
            color: #fff;
        }

        &.danger {
            color: #c62828;
        }
    }
</style>
