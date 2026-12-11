/* The CAJCL Student Waiver and Permission, filled in for 2027, to print.
 *
 * PUBLIC (#/waiver): a parent prints it from the join page or Resources. The
 * wording is CAJCL's template (docs/carl/student-waiver-template-draft.md,
 * December 2026) with its blanks filled for this convention; change it only
 * when CAJCL changes the template. Printing hides the site around it (the
 * `.print-only-doc` rules in app.css) so it fits one page.
 */

import { add, el, clear, button } from "../ui.js";
import { state } from "../main.js";

const BLANK = " ".repeat(36);

function facts() {
  const c = state.convention || {};
  const ordinal = c["convention.ordinal"] || "72nd";
  return {
    event: `${ordinal} CAJCL State Convention`,
    school: c["convention.venue_name"] || "University High School",
    dates: "March 12–13, 2027",
    end: "March 13, 2027",
    place: "Irvine",
  };
}

function line(label) {
  return el("span", { class: "waiver__blank" }, label ? `(${label}) ` : "", el("u", {}, BLANK));
}

export async function waiverPage(host) {
  clear(host);
  const f = facts();
  add(host,
    el("div", { class: "btn-row no-print" },
      button("Print", { variant: "btn--primary", onclick: () => window.print() }),
      el("a", { class: "btn btn--quiet", href: "#/privacy" }, "Privacy policy")),
    el("article", { class: "doc waiver print-only-doc" },
      el("h1", {}, `CAJCL Student Waiver and Permission, ${f.event}, ${f.dates}, `
                 + `${f.school}, ${f.place}`),
      el("p", {}, el("strong", {},
        "The waiver and permission must be completed for each student and "
        + "include a parent or guardian signature.")),
      el("p", {}, "I hereby give permission for my child or legal ward, ",
        line("Print Name"), ", a student at ", line("Print School"),
        `, to participate in the entirety of the California Junior Classical `
        + `League ${f.event} at ${f.school} on ${f.dates}.`),
      el("p", {},
        "I, the undersigned parent or guardian having legal custody of the "
        + "above named student, give permission to the California Junior "
        + `Classical League (CAJCL), ${f.school}, their officers, trustees, `
        + "directors, employees, agents, teachers and volunteers to apply "
        + "emergency medical care for my child. I have also completed and "
        + "signed the CAJCL Convention Medical Form. I, the undersigned, hereby "
        + "authorize any health care practitioner to perform any examination "
        + "and evaluation, X-Ray study, laboratory test, medical or surgical "
        + "diagnosis or treatment, including administration of local "
        + "anesthetics, and hospital care which is deemed medically necessary "
        + "when I am unavailable to provide consent either in person, or by "
        + "telephone, at the time treatment is necessary. The authorization is "
        + "given pursuant to the provisions of Section 6910 of the California "
        + "Family Code."),
      el("p", {},
        "I hereby authorize any health care practitioner who had provided "
        + "treatment to the above named minor pursuant to the provisions of "
        + "Section 6910 of the California Family Code to surrender physical "
        + "custody of such minor to an authorized CAJCL agent upon the "
        + "completion of treatment. This authorization is given pursuant to "
        + "Section 1283 of the Health and Safety Code of California."),
      el("p", {},
        `These authorizations shall remain in effect through ${f.end}, unless `
        + "sooner revoked in writing delivered to an authorized CAJCL agent."),
      el("p", {},
        "I fully understand that my child is to accept all rules and "
        + "requirements governing conduct during this event and all school "
        + "rules apply as well. It is understood that any child determined to "
        + "be in violation or unfulfilling of these behavior standards will be "
        + "sent home at their parent’s or guardian’s expense."),
      el("p", {},
        "I, the undersigned, hereby understand and acknowledge the risks "
        + `associated with participation in the ${f.event} held at ${f.school} `
        + `and I, the undersigned, release and discharge CAJCL, ${f.school}, `
        + "and their officers, trustees, directors, employees, agents, teachers "
        + "and volunteers from any and all liability arising out of, relating "
        + "to, or in connection with the above-described event. For purposes "
        + "of this release and waiver, liability means any and all claims, "
        + "demands, losses, causes of action, suits or judgments due to any "
        + "injury or illness to the person or because of any loss or damage to "
        + "property that occurs while relating to the above-described event "
        + "and that results from any cause other than the willful misconduct "
        + `of CAJCL, ${f.school}, or its affiliates.`),
      el("p", {},
        "I, the undersigned, give permission to CAJCL to collect the Personally "
        + "Identifiable Information of the above named student, including name, "
        + "school, grade, and meal preference; to use it for the purposes of "
        + "administering this event, such as registration, communication, and "
        + "contest scoring; and to retain it for a period after the event, in "
        + "accordance with the CAJCL Privacy Policy (",
        el("a", { href: "https://bit.ly/CAJCLPrivacyPolicy" },
          "https://bit.ly/CAJCLPrivacyPolicy"), ")."),
      el("p", {},
        "I, the undersigned, also give permission to CAJCL to use the name and "
        + "photographic likeness of the above named student in all forms and "
        + "media for advertising, trade, and any other lawful purposes. I "
        + "understand that I will not receive any compensation, financial or "
        + "otherwise."),
      el("p", {},
        "I give my permission to the above-named student to participate in "
        + "various athletic and academic events and workshops at the CAJCL "
        + `${f.event} at ${f.school} with the exception of the following `
        + "activities:"),
      el("div", { class: "waiver__lines" }, el("span", {}), el("span", {})),
      el("div", { class: "waiver__sign" },
        el("p", {}, el("strong", {}, "Parent/Guardian Name"), el("span", { class: "waiver__rule" })),
        el("p", {}, el("strong", {}, "Parent/Guardian Signature"), el("span", { class: "waiver__rule" }),
          el("strong", {}, "Date"), el("span", { class: "waiver__rule waiver__rule--short" })),
        el("p", { class: "small" },
          "(If the student is 18 or older, the student signs in place of a parent)"))));
}
