# Contributing to TRADECORE

Thank you for contributing to the TRADECORE enterprise software platform.

## Development Rules & Workflow

1. **Branching Strategy**:
   - Never commit directly to `main`.
   - Create feature branches off `develop`: `git checkout -b feature/<feature-name>`.
   - Submit pull requests for code review into `develop`.

2. **Coding Standards**:
   - Follow PEP 8 guidelines for all Python code.
   - Use decimal fields for currency amounts, never float.
   - Always enforce tenant scoping through `business=request.business` in all views and querysets.
   - Server-side validate all incoming data.
   - Do not leave dead links or non-functional buttons.

3. **Testing**:
   - Run `python manage.py test` before opening any PR.
   - Add unit tests for every new business logic service or view.

4. **Security & Secrets**:
   - Never commit `.env` files, API keys, or production database credentials.
   - Maintain `.gitignore` integrity.

5. **Pair Programming & Collaboration**:
   - For collaborative features, credit all contributors using Git `Co-authored-by:` metadata trailers in the commit message.
   - All pair-engineered code contributions must adhere to clean architecture and peer-review standards before merging into the default branch.

6. **Pull Request & Merge Protocols**:
   - Provide clear, descriptive pull request titles following conventional commit semantics (`feat:`, `fix:`, `docs:`, `refactor:`).
   - Ensure all automated checks and linting pass before merging.
   - Maintain a linear and clean git history on the default production branch.
