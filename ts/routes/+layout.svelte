<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import "./base.scss";

    import { Willow, WillowDark } from "@svar-ui/svelte-grid";
    import { onMount, setContext } from "svelte";

    import { modalsKey, touchDeviceKey } from "#lib/components/context-keys.js";

    setContext(modalsKey, new Map());
    setContext(touchDeviceKey, "ontouchstart" in document.documentElement);

    let isDark = false;

    function applyTheme(dark: boolean): void {
        isDark = dark;
        document.body.classList.toggle("nightMode", dark);
        document.body.classList.toggle("night_mode", dark);
    }

    onMount(() => {
        const mq = window.matchMedia("(prefers-color-scheme: dark)");
        applyTheme(mq.matches);
        const onChange = (ev: MediaQueryListEvent) => applyTheme(ev.matches);
        mq.addEventListener("change", onChange);
        return () => mq.removeEventListener("change", onChange);
    });
</script>

{#if isDark}
    <WillowDark fonts={false}>
        <div class="anki-svar-root">
            <slot />
        </div>
    </WillowDark>
{:else}
    <Willow fonts={false}>
        <div class="anki-svar-root">
            <slot />
        </div>
    </Willow>
{/if}

<style>
    .anki-svar-root {
        height: 100vh;
        display: flex;
        flex-direction: column;
        background: var(--wx-background);
        color: var(--wx-color-font);
        font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", system-ui,
            sans-serif;
        --wx-font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", system-ui,
            sans-serif;
        /* Tint unmodified SVAR themes with Anki's color tokens */
        --wx-color-primary: var(--button-primary-bg);
        --wx-color-link: var(--fg-link);
    }
</style>
