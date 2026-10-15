// pibiAssistant - AIDA Widget Onboarding Module
// Simplified: all onboarding happens in the SPA. Widget just shows a redirect screen.

/**
 * Widget Onboarding Module
 * Shows a "Complete setup" screen that redirects to the SPA for all onboarding.
 * The widget only shows the chat interface when setup + consent are fully complete.
 */
window.PAOWidgetOnboarding = {
	/**
	 * Show setup-required screen with a button to open the SPA.
	 * Replaces all previous inline onboarding (registration, user connect, onboarding chat).
	 *
	 * @param {Object} widget - Widget instance
	 * @param {'not_registered'|'needs_consent'} context - Why setup is needed
	 */
	show_setup_required(widget, context) {
		const $messages = widget.$widget.find(".pao-messages");
		const $inputArea = widget.$widget.find(".pao-input-area");

		// Hide chat elements
		$inputArea.hide();

		const messages = {
			not_registered: {
				title: __("Welcome to AIDA!"),
				subtitle: __("Your intelligent assistant from pibiCo"),
				admin_action: __("Open AIDA"),
				admin_hint: __("Opens the full AIDA assistant."),
				no_admin: __("Please ask your administrator to enable AIDA for this site."),
			},
			needs_consent: {
				title: __("AIDA privacy notice"),
				subtitle: __("Before you use AIDA: what you write, the files you attach and the ERP data its tools read for you are sent to the AIDA service configured on this site and to the AI providers it uses, to prepare the answer. Do not send data you are not allowed to share. Conversations are stored in this ERP."),
				admin_action: __("I understand"),
				admin_hint: "",
			},
		};

		const msg = messages[context] || messages.needs_consent;
		// Configuring the site belongs to an admin; consent is the user's own to give.
		const showButton = widget.is_admin || context !== "not_registered";

		const html = `
			<div class="pao-onboarding">
				<div class="pao-onboarding-header">
					<img class="aida-avatar" src="/assets/pibiassistant/chat/widget/aida-icon.svg" alt="AIDA" width="80" height="80" style="border-radius:50%;margin-bottom:10px;">
					<h2>${msg.title}</h2>
					<p>${msg.subtitle}</p>
				</div>

				${
					showButton
						? `
					<div class="pao-setup-section">
						<button class="btn btn-primary btn-lg pao-setup-btn">
							${msg.admin_action}
						</button>
						<p class="pao-setup-hint">${msg.admin_hint}</p>
					</div>
				`
						: `
					<div class="pao-contact-admin">
						<p><i class="ph ph-warning" aria-hidden="true"></i><span>${msg.no_admin}</span></p>
					</div>
				`
				}
			</div>
		`;

		$messages.html(html);

		if (showButton) {
			widget.$widget.find(".pao-setup-btn").on("click", () => {
				if (context === "needs_consent") {
					this.accept_privacy(widget);
				} else {
					this.open_spa();
				}
			});
		}
	},

	/**
	 * Record the user's acceptance of the privacy notice, then open the chat.
	 * @param {Object} widget - Widget instance
	 */
	async accept_privacy(widget) {
		await frappe.call({
			silent: true,
			method: "pibiassistant.pibiassistant_chat.api.privacy.acknowledge_privacy",
			type: "POST",
		});
		widget.privacy_consent_complete = true;
		widget.$widget.find(".pao-messages").html(widget._welcome_html || "");
		widget.$widget.find(".pao-input-area").show();
		if (widget.can_use && widget.user_setup_complete) widget.update_context();
		widget.$widget.find(".pao-input").focus();
	},

	/**
	 * Open the SPA for onboarding.
	 */
	open_spa() {
		window.open("/aida", "_blank");
	},
};
