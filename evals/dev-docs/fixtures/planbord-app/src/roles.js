// The roles of Planbord and what each role may do. The server checks the same table.
export const ROLES = {
  po: ["item.create", "item.edit", "item.move", "item.order", "release.create", "release.publish", "members.invite"],
  dev: ["item.create", "item.edit", "item.move", "item.linkBranch"],
  tester: ["item.move", "item.comment"],
};

// A tester moves an item from Review to Done, or back to Doing. Only the product owner publishes a release.
export const MOVES = {
  po: [["backlog", "doing"], ["doing", "backlog"]],
  dev: [["backlog", "doing"], ["doing", "review"]],
  tester: [["review", "done"], ["review", "doing"]],
};
