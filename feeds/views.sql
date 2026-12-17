set TimeZone = 'UTC';

-- Views over all runs in feeds/store/<project>/<run>/*.jsonl. Run from the repository root.
-- Tables keep every run. The "latest" views give the state as of the newest run that saw an item.

create or replace view items_all as
  select *, regexp_extract(filename, '/([0-9TZ-]+)/[a-z]+\.jsonl$', 1) as run
  from read_json_auto('feeds/store/*/*/items.jsonl', filename = true, union_by_name = true);
create or replace view items as
  select * exclude (rn) from (
    select *, row_number() over (partition by project, item order by run desc) as rn from items_all) where rn = 1;

create or replace view snapshots as
  select * from read_json_auto('feeds/store/*/*/snapshots.jsonl', union_by_name = true);
create or replace view latest as
  select * exclude (rn) from (
    select *, row_number() over (partition by project, item order by observed_at desc) as rn from snapshots) where rn = 1;

create or replace view events as
  select distinct * from read_json_auto('feeds/store/*/*/events.jsonl', union_by_name = true);
create or replace view paths as
  select distinct * from read_json_auto('feeds/store/*/*/paths.jsonl', union_by_name = true);
create or replace view links as
  select distinct * from read_json_auto('feeds/store/*/*/links.jsonl', union_by_name = true);
create or replace view owners as
  select * from read_json_auto('feeds/store/*/*/owners.jsonl', union_by_name = true);
create or replace view streams as
  select * from read_json_auto('feeds/store/*/*/streams.jsonl', union_by_name = true);

-- Is a login an insider: a member role on GitHub as last seen, or named in an owner file at the latest run.
create or replace view insiders as
  select distinct project, login from (
    select i.project, lower(i.author) as login from items i join latest l using (project, item)
      where l.role in ('MEMBER', 'OWNER', 'COLLABORATOR')
    union all
    select project, login from owners where observed_at = (select max(observed_at) from owners o2 where o2.project = owners.project));

-- A commit with its size, from its paths.
create or replace view commit_size as
  select project, item, count(*) as files,
         count(*) filter (where status = 'A') as added, count(*) filter (where status = 'D') as deleted,
         list(distinct top) as tops
  from paths group by project, item;

-- Top-level entries that did not exist at the last commit before the window, with the commit that added them.
create or replace view new_tops as
  select p.project, p.top, min(i.date) as first_date, count(distinct p.item) as commits, arg_min(i.title, i.date) as first_commit
  from paths p join items i using (project, item)
  where p.status = 'A' and p.new_top group by p.project, p.top;

-- The completeness check: a stream whose stored count differs from the source's count is broken.
-- The latest run per stream and window. Earlier runs stay in the table streams.
create or replace view stream_check as
  select project, stream, start, "end", observed_at, stored, source,
         case when note like 'FAILED%' then note when source is null then 'no source count' when stored = source then 'complete'
              else 'differs by ' || (source - stored)::varchar end as status
  from (select *, row_number() over (partition by project, stream, start, "end" order by observed_at desc) as rn from streams)
  where rn = 1;

-- Text of items. A body is stored when it first appears and again only when it changes.
create or replace view bodies as
  select * from read_json_auto('feeds/store/*/*/bodies.jsonl', union_by_name = true);
create or replace view latest_body as
  select * exclude (rn) from (
    select *, row_number() over (partition by project, item order by observed_at desc) as rn from bodies) where rn = 1;

-- Saved queries. They sort and join, they remove nothing. The agents of the first tests asked for these.

-- Pull requests and issues with their latest state.
-- MERGED_OUTSIDE: closed on GitHub with no merge, but a commit of the same repository carries the number.
create or replace view prs as
  select i.project, i.item, i.date, i.created, i.base,
         case when l.state = 'CLOSED' and c.pr is not null then 'MERGED_OUTSIDE' else l.state end as state,
         i.additions, i.deletions, i.files, i.author, l.role, l.labels, l.comments, l.reviews, i.title, i.url
  from items i join latest l using (project, item)
  left join (select distinct project, regexp_extract(item, '^(.*:)?commit/', 1) as scope, pr
             from items where kind = 'commit' and pr is not null) c
    on c.project = i.project and c.scope = regexp_extract(i.item, '^(.*:)?pr/', 1)
       and c.pr = try_cast(regexp_extract(i.item, 'pr/(\d+)$', 1) as bigint)
  where i.kind = 'pr';
create or replace view issues as
  select i.project, i.item, i.date, i.created, l.state, l.reason, i.author, l.role, l.pinned, l.labels,
         l.comments, l.reactions, l.sub_total, l.sub_done, i.title, i.url
  from items i join latest l using (project, item) where i.kind = 'issue';

-- Branches that pull requests target: shows release branches that are cut and not yet tagged.
create or replace view bases as
  select project, base, count(*) as prs, count(*) filter (where state like 'MERGED%') as merged, min(date) as first_date, max(date) as last_date
  from prs group by project, base;

-- Task lists in the latest text of an item: boxes ticked and open.
create or replace view task_lists as
  select project, item, len(regexp_extract_all(text, '- \[[xX]\]')) as done, len(regexp_extract_all(text, '- \[ \]')) as todo
  from latest_body where text like '%- [%';

-- Versions of the body of pinned issues: created, then each edit with the lines added and removed, in document order.
create or replace view body_edits as
  select project, item, date, actor, kind, lines, added, removed from events where kind in ('body-created', 'body-edited');

-- Where the commits go: files added and deleted per directory (three levels), and commits per top-level entry.
create or replace view dir_churn as
  select project, regexp_extract(path, '^((?:[^/]+/){0,2}[^/]+)', 1) as dir, count(*) filter (where status = 'A') as added,
         count(*) filter (where status = 'D') as deleted, count(distinct item) as commits
  from paths group by project, dir;
create or replace view top_share as
  select project, top, count(distinct item) as commits from paths group by project, top;

-- Repositories of the organisation with their latest state.
create or replace view org_repos as
  select i.project, i.title as repo, i.created, l.pushed, l.archived, l.stars, l.description, i.fork
  from items i join latest l using (project, item) where i.kind = 'repo';
