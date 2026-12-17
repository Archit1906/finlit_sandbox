export const themeKey = "finlit-theme";
export const themeBootstrap = `try{const t=localStorage.getItem("${themeKey}");if(t==="light"||t==="dark")document.documentElement.dataset.theme=t}catch{}`;
