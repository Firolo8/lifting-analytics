# Contributing to Lifting Analytics

Thank you for considering a contribution!  This project is built by and
for lifters who care about data quality, maintainability and user
experience.  The following guidelines help keep the codebase clean and
collaborative.

## Development workflow

1. **Fork and branch** – fork the repository to your own account and
   create a feature branch off of `main` for your change.  Use a
   descriptive branch name (`feat/…`, `fix/…`, etc.).
2. **Install dependencies** – set up Python and Node environments as
   described in the [README](README.md).  Run `pip install -r
   backend/requirements.txt` and `npm install` in the frontend.
3. **Pre‑commit hooks** – install the pre‑commit hooks so that code
   linters and formatters run automatically before each commit:

   ```bash
   pip install pre-commit
   pre-commit install
   ```

4. **Write tests** – when adding a new feature or fixing a bug, write
   unit tests in `backend/app/tests/` for backend changes and
   Playwright/Jest tests in `frontend` for UI changes.  Run tests with:

   ```bash
   pytest --cov=backend/app
   npm run test:e2e
   ```

5. **Run static checks** – ensure your changes pass type checks and
   linters:

   ```bash
   # backend
   black --check backend
   ruff backend
   isort --check-only backend
   mypy backend

   # frontend
   npm run lint
   ```

6. **Commit and push** – use clear commit messages.  Push your branch
   to your fork and open a pull request against the main repository.

## Pull request guidelines

* Keep PRs focused and limited in scope.  If you’re addressing
  unrelated issues, open separate PRs.
* Include a succinct description of your changes and reference any
  related issues.
* Ensure the CI pipeline passes (GitHub Actions will run tests and
  linters automatically).
* Respond to feedback and revise your PR as necessary.  Once approved,
  it will be merged by a maintainer.

We appreciate all contributions, whether they are bug fixes, new
features or improvements to documentation.  Happy lifting and coding!