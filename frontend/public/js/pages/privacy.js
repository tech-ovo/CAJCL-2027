/* Privacy: the CAJCL Privacy Policy, then what this website does with it.
 *
 * PUBLIC, and linked from the footer of every page and from the join page,
 * because a parent reads it before anyone signs anything.
 *
 * PART ONE is the CAJCL Privacy Policy word for word (docs/carl/privacy-draft.md,
 * effective December 10, 2026). Change it only when CAJCL changes it.
 *
 * PART TWO is this website's own practice, which is narrower than the policy
 * allows: docs/PRIVACY.md §9. When what the site collects, who sees it, where
 * it goes or how long it is kept changes, change both together. The policy
 * itself commits to no retention period; the site deletes 60 days after the
 * convention (`retention.purge_on`, May 12, 2027).
 */

import { add, el, clear } from "../ui.js";

const CONTACT = "state@uhsjcl.org";

function list(...items) {
  return el("ul", {}, ...items.map((item) => el("li", {}, item)));
}

function mail(address) {
  return el("a", { href: `mailto:${address}` }, address);
}

export async function privacyPage(host) {
  clear(host);
  add(host, el("article", { class: "doc" },
    el("h1", {}, "Privacy"),
    el("p", { class: "lede" },
      "The CAJCL Privacy Policy, then how this convention website follows it."),
    // Not an #anchor link: the hash is the router's.
    el("p", {}, el("a", { href: "#/privacy", onclick: (event) => {
      event.preventDefault();
      const target = document.getElementById("privacy-site");
      if (target) target.scrollIntoView({ block: "start" });
    } }, "Skip to this website")),

    // --- Part one: the CAJCL Privacy Policy, verbatim -------------------
    el("h2", {}, "California Junior Classical League (CAJCL) Privacy Policy"),
    el("p", { class: "label" }, "Effective December 10, 2026"),
    el("p", {},
      "This Privacy Policy explains how the California Junior Classical League "
      + "(“we”) collects, uses, and safeguards personal information collected "
      + "through our event registration forms, activities, and websites, "
      + "including ", el("a", { href: "https://www.cajcl.org", target: "_blank",
                               rel: "noopener noreferrer" }, "cajcl.org"),
      ", the chapter registration database, and other websites and digital "
      + "tools used by convention hosts."),
    el("p", {},
      "For the purposes of this policy, “you” refers to any attendee of or "
      + "participant in CAJCL events, including teachers, parents, chaperones, "
      + "volunteers, and students for whom a parent or guardian has provided "
      + "consent to attend."),

    el("h3", {}, "1. Information We Collect"),
    el("p", {}, "When you register for or attend our events, we may collect "
              + "the following information:"),
    list(
      "Contact Information: Name, email address, and phone number for "
      + "attendee, parent/guardian, and emergency contact.",
      "Event Logistics: Grade, Latin level, Greek level, dietary preferences, "
      + "activity interest.",
      "Medical information for emergencies and accommodations: medical "
      + "conditions, prescribed and over-the-counter medication, allergies "
      + "(including food allergies).",
      "Media: Photos or video recordings taken during live and virtual events.",
      "Student work: contest entries, artwork, and photographs submitted by "
      + "students"),
    el("p", {}, "When a sponsor registers a chapter with the CAJCL, we may "
              + "collect the following additional information:"),
    list(
      "Chapter Information: sponsor name, phone, and email, school address, "
      + "chapter size",
      "Billing information: payment method (check, credit card, PayPal), "
      + "billing address"),
    el("p", {},
      "CAJCL websites may automatically collect information in aggregate about "
      + "visiting traffic, such as pages visited, browser type, and website "
      + "usage statistics."),
    el("p", {},
      "CAJCL does not knowingly collect or retain Personally Identifiable "
      + "Information (PII) from children under the age of 13 without parental "
      + "consent."),

    el("h3", {}, "2. How We Use Your Information"),
    el("p", {}, "We collect your data solely to:"),
    list(
      "Process event registration and plan activities, including logistics, "
      + "venues, and materials.",
      "Communicate event updates, reminders, or schedule changes.",
      "Contact emergency services if an urgent health/safety situation arises.",
      "Promote CAJCL events, scholarships, and resources and share contest "
      + "results among CAJCL members and on social media."),
    el("p", {}, "We do not sell, rent, or trade your personal information to "
              + "third parties or commercial entities."),
    el("p", {}, "CAJCL may disclose information when required by law or to "
              + "protect someone's health or safety."),

    el("h3", {}, "3. Data Sharing and Third-Party Tools"),
    el("p", {},
      "We process event data using third-party service providers that to the "
      + "best of our knowledge meet industry-standard data security protocols "
      + "and do not sell the data we upload or use it for advertising (e.g., "
      + "Google Drive, Modal, Turso). CAJCL may use reputable AI services "
      + "(e.g., Gemini, Claude) to process event data, and we opt out of "
      + "sharing data for model training when possible. CAJCL is not "
      + "responsible for the privacy practices of any external sites."),
    el("p", {},
      "Information is accessible only to authorized representatives of CAJCL "
      + "who require access to run the event, including adult and student "
      + "officers of the CAJCL and event host schools. Chapter sponsors may be "
      + "given access to data for their own school, and individuals may be "
      + "given access to their own data. Sponsors and other volunteers may be "
      + "given access to limited student data in their capacity as judges or "
      + "moderators of activities at CAJCL events."),

    el("h3", {}, "4. Media and Photo Release"),
    el("p", {},
      "We frequently photograph and record our events for organizational "
      + "archives and social media promotion. By signing the Waiver and "
      + "Permission form required to attend events, you are giving permission "
      + "to CAJCL to use your name and photographic likeness in all forms and "
      + "media for advertising, trade, and any other lawful purposes and "
      + "certifying that you understand that you will not receive any "
      + "compensation, financial or otherwise. If you have concerns about the "
      + "specific use of your name or likeness, please reach out to the event "
      + "organizers or contact us at the information below."),

    el("h3", {}, "5. Retention & Your Rights"),
    el("p", {},
      "Event registration details are retained only as long as necessary to "
      + "complete event operations and post-event reporting, after which "
      + "non-essential records are deleted."),
    el("p", {},
      "You may request access to, correction of, or complete deletion of your "
      + "personal data at any time by contacting us at the information below. "
      + "Deletion of personal data may impact your ability to participate in "
      + "upcoming events that rely on such data for safe functioning."),

    el("h3", {}, "6. Contact Us"),
    el("p", {},
      "For questions regarding this policy or to request data removal, please "
      + "contact the CAJCL State Co-Chair in charge of data and registration: ",
      mail("cochair@cajcl.org")),
    el("p", {},
      "We also recommend that you copy our State Chair on all communication: ",
      mail("statechair@cajcl.org"), "."),

    // --- Part two: this website ----------------------------------------
    el("h2", { id: "privacy-site" }, "This website"),
    el("p", {},
      "The convention website collects less than the policy allows, and "
      + "deletes it on a fixed date."),

    el("h3", {}, "What it stores"),
    list(
      "Students: name (and, if they choose, how to say it), chapter, grade, "
      + "Latin level, meal preference, and the events, tests, and contests "
      + "they choose, plus any contest entries or photos they upload. No "
      + "email address, phone number, or home address.",
      "Adults: name, email address, phone number, meal preference, and "
      + "volunteer choices.",
      "Sponsors and convention chairs: the email address their sign-in codes "
      + "are sent to.",
      "Chapters: payments received.",
      "For security: a scrambled copy of each login token and of each "
      + "visitor's network address."),
    el("p", {},
      "Medical information is never typed into the website. Signed waivers "
      + "and medical forms are mailed by the sponsor, who also uploads a scan "
      + "of each to the chapter's own Google Drive folder, shared only with "
      + "the chapter's sponsors and the Registration Chairs."),

    el("h3", {}, "Who sees it"),
    list(
      "A sponsor sees their own chapter.",
      "The Convention Presidents and Registration Chairs see every chapter.",
      "Other chairs see only what their job needs. Contest judges see entries "
      + "without names or chapters.",
      "The public sees totals and the schedule, never names."),

    el("h3", {}, "How it is protected"),
    list(
      "Every connection is encrypted, and so is the stored database.",
      "Sponsors and chairs confirm each new sign-in with a code sent to their "
      + "email.",
      "Every change to a record is logged.",
      "The site has no advertising or tracking code."),

    el("h3", {}, "When it is deleted"),
    el("p", {},
      "Names, contact details, uploaded files, scanned forms, and photos are "
      + "deleted on May 12, 2027, 60 days after the convention. What remains "
      + "is anonymous: person number, chapter, grade, Latin level, and contest "
      + "placements. A sponsor can delete a student's information sooner."),

    el("h3", {}, "Questions"),
    el("p", {},
      "About this website, or to see, correct, or delete your child's "
      + "information: ", mail(CONTACT), ", or your child's sponsor."),

    el("p", {},
      el("a", { href: "#/join" }, "Join your chapter"), " · ",
      el("a", { href: "#/waiver" }, "Student waiver"), " · ",
      el("a", { href: "#/" }, "Welcome page"))));
}
