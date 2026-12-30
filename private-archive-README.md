# Private family archive

Keep original family records, photographs, recordings, and sensitive
information in a private, access-controlled archive outside this Git
repository. Maintain appropriate backups and limit access to people
authorised by the family.

Use stable source IDs in repository notes to refer to archive items. Do not
put private file paths, private URLs, identity documents, medical details,
or sensitive information about living people in Git, including in commit
messages.

The repository's `.gitignore` excludes common document and media formats
and known archive folders as a precaution. It is not a security boundary:
check `git status` and review every proposed change before committing.
