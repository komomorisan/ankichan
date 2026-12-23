<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import "./base.scss";
    import "./skeleton.css";

    import { onMount, setContext } from "svelte";

    import { modalsKey, touchDeviceKey } from "#lib/components/context-keys.js";

    setContext(modalsKey, new Map());
    setContext(touchDeviceKey, "ontouchstart" in document.documentElement);

    function applyTheme(dark: boolean): void {
        document.documentElement.classList.toggle("dark", dark);
        document.documentElement.setAttribute("data-mode", dark ? "dark" : "light");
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

<slot />
