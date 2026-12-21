import Board from "./views/Board.vue";
import ItemEdit from "./views/ItemEdit.vue";
import Releases from "./views/Releases.vue";
import ReleaseCreate from "./views/ReleaseCreate.vue";
import Members from "./views/Members.vue";

export const routes = [
  { path: "/", redirect: "/bord" },
  { path: "/bord", component: Board },
  { path: "/items/:id", component: ItemEdit },
  { path: "/releases", component: Releases },
  { path: "/releases/nieuw", component: ReleaseCreate },
  { path: "/leden", component: Members },
];
