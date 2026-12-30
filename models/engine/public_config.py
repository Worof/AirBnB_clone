#!/usr/bin/python3
"""The public Supabase settings that the deployed website reads with.

A publishable key is made to be public. Row level security limits it to
reading listings; it can't change data or see emails and passwords. Never
put a secret key (`sb_secret_...`) here: that belongs in SUPABASE_KEY.
"""

SUPABASE_URL = "https://zoldurynzvpdshdicqtv.supabase.co"
SUPABASE_KEY = "sb_publishable_SRNw8wqyiYU2fIqI1SOXZw_arNrIAJR"
