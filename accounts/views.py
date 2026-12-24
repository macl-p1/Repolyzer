# STEP 3: sign-up. Django already provides login and logout.
#
# DATA FLOW (sign-up):
#   GET  /accounts/signup/ -> view -> empty form -> template
#   POST /accounts/signup/ -> view -> form validates -> User row -> redirect
#
# TODO 3: write SignUpView using the generic CreateView. It needs:
#   - form_class:    Django's UserCreationForm
#   - template_name: the sign-up template
#   - success_url:   the login page (use reverse_lazy, not reverse)
