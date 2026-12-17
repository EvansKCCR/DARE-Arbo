# DARE-Arbo project and collaborator workspace

[Open the hosted workspace](https://dare-arbo-pg.streamlit.app/) · [Back to the project README](../README.md)

The public pages describe the DARE-Arbo study and provide online readers for selected project materials. Visitors can read these pages without signing in. The separate [appraisal tool](https://dare-arbo-tool.streamlit.app/) is available to researchers and reviewers without collaborator access.

The collaborator workspace is invite-only. Approved collaborators sign in using a Supabase email code. Signing in does not itself grant access: the server checks the project's approved email list. Authorized features include the collaborator document library and project coordination tools. Public feedback is write-only; submissions are not published on the site.

## Run locally

Use Python 3.11 or a compatible newer version. From this directory, in an activated virtual environment:

```bash
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

You can preview public pages without production credentials. To run the automated checks in this checkout:

```bash
python -m unittest discover -s tests -v
```

## Deploy the workspace

1. In Streamlit Community Cloud, select the intended release branch and use `DARE-Arbo_project_page/streamlit_app.py` as the entry point. Keep [requirements.txt](requirements.txt), the app modules, and approved public assets with that release. See Streamlit's [deployment file layout](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/file-organization).
2. For invite-only access, use the [example secret keys](.streamlit/secrets.toml.example) as a schema and configure the actual values in [Streamlit Secrets](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management). Configure `[supabase_auth]`, a private `[supabase_storage]` bucket, and the server-side `[access]` allowlist. Register approved users with Supabase Auth and configure `[project_management]` and `[email]` only for the administrative and notification features you enable.
3. Never commit actual credentials, private collaborator lists or workbooks, assessment files, service keys, or mail passwords. Keep static file serving disabled, and publish only materials approved for public release. An online reader is not a protection against copying public content.
4. Verify the published site while signed out, with an unapproved account, and with an approved test account. Test sign-out, private library access, and a permitted upload/download using a non-sensitive file. If feedback or notifications are enabled, confirm that test submissions reach the intended private destination and are never listed publicly.

For information about handling of sign-in, documents, and feedback, see the [project privacy policy](https://evanskccr.github.io/DARE-Arbo/privacy.html). For access or support questions, [email the DARE-Arbo team](mailto:evansasamoahadu@gmail.com).
