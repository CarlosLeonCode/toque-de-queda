import { make } from "../riddles/sheet";
import { PRINT } from "./script";

/** The four of them before the white church, on a sunny day of last year. */
const DRAWN = `<svg viewBox="0 0 200 140" aria-hidden="true">
  <path fill="#8cc3dd" d="M0 0h200v140H0z"/><path fill="#fff" opacity=".7" d="M14 26h34l-6-8H24zM150 18h36l-8-7h-18z"/>
  <path fill="#4b7f56" d="M0 78 34 62l40 12 60-16 66 20v62H0z"/><path fill="#d8cbb0" d="M0 104h200v36H0z"/><path fill="#c6b797" d="M70 104h60l22 36H48z"/>
  <path fill="#f6f1e4" d="M56 50h72v54H56z"/><path fill="#c4553a" d="M50 52 92 28l42 24z"/><path fill="#e4dcc8" d="M56 50h72v5H56z"/>
  <path fill="#f6f1e4" d="M128 30h22v74h-22z"/><path fill="#c4553a" d="M125 31 139 12l14 19z"/><path fill="#6b5a48" d="M134 38h10v14h-10zM138 4h2v10h-2zM135 7h8v2h-8z"/>
  <path fill="#7a4a2e" d="M82 104V80a10 10 0 0 1 20 0v24z"/><path fill="#7fa6b8" d="M64 66h9v14h-9zM111 66h9v14h-9z"/>
  <path fill="#2f3f5e" d="M66 116h5v16h-5zM74 116h5v16h-5z"/><path fill="#b5432f" d="M63 94h19v24H63z"/><path fill="#c98f66" d="M67 81h11v13H67z"/><path fill="#2b211c" d="M66 78h13v6H66z"/>
  <path fill="#e2b13c" d="M116 96h16l4 30h-24z"/><path fill="#c98f66" d="M119 83h10v13h-10zM118 126h4v7h-4zM126 126h4v7h-4z"/><path fill="#3a2419" d="M117 80h14v6h2v14h-4V87h-10v8h-2z"/>
  <path fill="#d86a8c" d="M93 109h12l3 14H90z"/><path fill="#c98f66" d="M95 98h8v11h-8zM94 123h3v9h-3zM101 123h3v9h-3z"/><path fill="#3a2419" d="M94 95h10v5H94zM92 98h2v8h-2zM104 98h2v8h-2z"/>
  <path fill="#a9743f" d="M140 118h18v8h-18zM141 126h3v7h-3zM153 126h3v7h-3zM155 109h9v10h-9zM163 113h4v4h-4zM138 113h3v7h-3z"/><path fill="#6b4424" d="M155 107h3v5h-3zM161 107h3v5h-3z"/>
</svg>`;

export function photograph(): HTMLElement {
  const picture = make("div", "portrait");
  picture.innerHTML = DRAWN;
  return make("div", "paper photo", picture, ...PRINT.lines.map((line) => make("p", "", line)));
}
