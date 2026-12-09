/* #/certamen -- kept so an old link, a bookmark or a printed sheet still
 * lands in the arena.
 *
 * The arena itself is a separate page, certamen/ (built from certamen-bot/),
 * served from the same origin so it reads the same sign-in. It asks the API
 * (/me/certamen*) who may play, for questions and for the verdicts. */

export function certamenPage() {
  location.replace("certamen/");
}
