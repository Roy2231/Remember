import { Link } from 'react-router-dom';
import Logo from '@/components/Logo';
import { ThemeSwitch } from '@/components/ThemeToggle';
import { CONTACT_EMAIL, LEGAL_UPDATED, SITE_NAME } from '@/lib/site';

const Mail = () => <a className="underline hover:text-ink" href={`mailto:${CONTACT_EMAIL}`}>{CONTACT_EMAIL}</a>;

function Section({ title, children }) {
    return (
        <section className="mt-8">
            <h2 className="text-base font-semibold">{title}</h2>
            <div className="mt-2 space-y-3 text-sm leading-6 text-muted [&_strong]:font-medium [&_strong]:text-ink [&_ul]:list-disc [&_ul]:space-y-1.5 [&_ul]:pl-5">{children}</div>
        </section>
    );
}

function LegalPage({ title, intro, children }) {
    return (
        <div className="min-h-screen">
            <header className="mx-auto flex max-w-3xl items-center justify-between px-5 py-5 sm:px-8">
                <Link to="/"><Logo /></Link>
                <nav className="flex items-center gap-4 text-sm text-muted">
                    <Link to="/terms" className="hover:text-ink">Terms</Link>
                    <Link to="/privacy" className="hover:text-ink">Privacy</Link>
                    <ThemeSwitch />
                </nav>
            </header>
            <main className="mx-auto max-w-3xl px-5 pb-20 pt-6 sm:px-8">
                <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
                <p className="mt-1 text-sm text-muted">Last updated {LEGAL_UPDATED}</p>
                <p className="mt-5 text-sm leading-6 text-muted">{intro}</p>
                {children}
            </main>
        </div>
    );
}

export function Privacy() {
    return (
        <LegalPage
            title="Privacy"
            intro={<>This page explains what {SITE_NAME} stores when you use this website, where it goes, and how to remove it. It covers this hosted service only. If you run the open-source software on your own computer or server, your data stays with you and none of this applies.</>}
        >
            <Section title="What we store">
                <ul>
                    <li><strong>Your GitHub profile.</strong> When you sign in we keep your GitHub account number, username, display name and picture address. We do not ask GitHub for your email address or your repositories, and we do not keep the access token GitHub gives us.</li>
                    <li><strong>What you put in.</strong> Agents, API keys, the messages sent through the Playground and the API, the replies, the memories extracted from them, the identifiers you give for your own end users, and the records of each request (traces) shown in the dashboard.</li>
                    <li><strong>Your model key, if you add one.</strong> It is encrypted before it is saved and is never shown again, to you or anyone else.</li>
                    <li><strong>Usage counts.</strong> How many requests your account made to the shared model each day, and how often each API key was used.</li>
                </ul>
                <p>API keys for {SITE_NAME} itself are stored only as a fingerprint (a hash), so the keys cannot be read back from our database.</p>
            </Section>

            <Section title="Who can see it">
                <p>Each account has a private workspace. Other accounts cannot see or search your agents, keys, memories or traces. The person who runs this service has access to the database for operating and fixing it, and does not look at your content except when needed for that or when the law requires it.</p>
                <p>We do not sell your data, show advertising, or use your content to train models.</p>
            </Section>

            <Section title="Where your content is sent">
                <p>To score, answer and extract memories, the text of your messages and the relevant memories are sent to a language model service:</p>
                <ul>
                    <li><strong>With your own model key</strong>, to the service you chose (OpenRouter, OpenAI, Anthropic, Groq or Google), under your account and that service's terms.</li>
                    <li><strong>Without one</strong>, to the shared model on this server, which is a free model reached through OpenRouter. Providers of free models may keep prompts and use them to improve their models. Do not send anything sensitive through the shared model. Add your own key if that matters to you.</li>
                </ul>
                <p>The service runs on Render (hosting) and Cloudflare (domain and network). They process requests on our behalf and may log technical details such as IP addresses. GitHub handles the sign-in.</p>
            </Section>

            <Section title="Cookies and tracking">
                <p>There are no analytics or advertising trackers. One short-lived cookie is set while you sign in, to make sure the sign-in finishes in the browser that started it. It is removed straight after. Your sign-in itself and your theme choice are kept in your browser's local storage.</p>
            </Section>

            <Section title="How long we keep it, and deleting it">
                <p>Your data is kept until you delete it. Sign-ins expire after 30 days. You can delete single memories, agents and keys in the dashboard. <strong>Model &amp; account → Delete my data</strong> erases your whole workspace at once and signs you out everywhere. It takes effect immediately and cannot be undone. Text already sent to a model service is subject to that service's own retention.</p>
                <p>You can also write to <Mail /> to ask for a copy of your data, a correction, or deletion.</p>
            </Section>

            <Section title="If you build on Remember">
                <p>When you send us information about your own users through the API, you decide what is sent and why. You are responsible for telling your users and for having the right to share it. Use identifiers that are not personal where you can.</p>
            </Section>

            <Section title="Children">
                <p>This service is not meant for anyone under 16.</p>
            </Section>

            <Section title="Changes and contact">
                <p>When this page changes, the date at the top changes. Questions: <Mail />.</p>
            </Section>
        </LegalPage>
    );
}

export function Terms() {
    return (
        <LegalPage
            title="Terms of use"
            intro={<>These terms cover the hosted {SITE_NAME} service on this website. By signing in or using the API you agree to them. The software itself is open source under the MIT license, which is separate from these terms and gives you the right to run your own copy.</>}
        >
            <Section title="The service">
                <p>{SITE_NAME} stores memories for AI agents and returns the relevant ones when asked. It is offered free of charge, as it is. It may change, have limits added, be interrupted or be shut down at any time. We will try to give notice before shutting down so you can get your data out.</p>
            </Section>

            <Section title="Your account">
                <p>You sign in with GitHub and must be at least 16. You are responsible for what happens under your account and for keeping your API keys secret. If a key leaks, revoke or replace it in the dashboard. One person or organization should not open many accounts to get around the limits.</p>
            </Section>

            <Section title="Your content">
                <p>What you store stays yours. You give us permission to store it and process it, including sending it to the language model service described on the <Link className="underline hover:text-ink" to="/privacy">Privacy</Link> page, only in order to run the service for you. You must have the right to store whatever you send, including information about your own users.</p>
                <p><strong>Keep your own copy of anything important.</strong> This is a free service without a guarantee against data loss.</p>
            </Section>

            <Section title="What is not allowed">
                <ul>
                    <li>Storing or sending anything illegal, or other people's personal information without the right to do so.</li>
                    <li>Storing passwords, payment card numbers, health records or similar highly sensitive information.</li>
                    <li>Trying to reach other accounts' data, getting around limits, overloading the service, or probing it for weaknesses without permission. To report a weakness, see the security policy in the source repository.</li>
                    <li>Using the shared model for bulk or automated workloads. Add your own model key for that.</li>
                </ul>
                <p>We may limit, suspend or remove an account that breaks these rules or puts the service at risk.</p>
            </Section>

            <Section title="Limits and your own model key">
                <p>The shared model has a small daily allowance for each account. There are also limits on requests each minute and on how much one account can store. With your own model key, requests run on your account with that service and you pay any charges it makes.</p>
            </Section>

            <Section title="Model output">
                <p>Replies, scores and extracted memories are produced by language models and can be wrong or incomplete. Check anything that matters before relying on it.</p>
            </Section>

            <Section title="No warranty, limited liability">
                <p>The service is provided “as is” and “as available”, without warranties of any kind. As far as the law allows, we are not liable for lost data, lost profits, or indirect or consequential damages arising from use of the service. Nothing here removes rights you have by law that cannot be waived.</p>
            </Section>

            <Section title="Ending use">
                <p>You can stop at any time and erase everything under <strong>Model &amp; account → Delete my data</strong>.</p>
            </Section>

            <Section title="Changes and contact">
                <p>We may update these terms. The date at the top shows the latest version, and continuing to use the service after a change means you accept it. Questions: <Mail />.</p>
            </Section>
        </LegalPage>
    );
}
