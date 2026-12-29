CREATE TEMP TABLE nums(x bigint);
INSERT INTO nums VALUES (NULL),(-1),(0),(1),(1),(2);
SELECT x, x = ANY(ARRAY[1,NULL,1]::bigint[]) AS repeated,
 x = ANY(ARRAY[]::bigint[]) AS any_empty, x <> ALL(ARRAY[]::bigint[]) AS all_empty,
 x = ANY(NULL::bigint[]) AS null_array FROM nums ORDER BY x NULLS FIRST;
DO $$
DECLARE
 a text; expr text; op text; n int; cond text; hits bigint; direct bigint; split_count bigint; tested int := 0;
BEGIN
 IF (2 = ANY(ARRAY[1,NULL,1]::bigint[])) IS NOT NULL
    OR (1 = ANY(ARRAY[1,NULL,1]::bigint[])) IS NOT TRUE
    OR (NULL::bigint = ANY(ARRAY[]::bigint[])) IS NOT FALSE
    OR (NULL::bigint <> ALL(ARRAY[]::bigint[])) IS NOT TRUE
    OR (1 = ANY(NULL::bigint[])) IS NOT NULL THEN
    RAISE EXCEPTION 'unexpected three-valued logic result';
 END IF;
 FOREACH n IN ARRAY ARRAY[-1,0,1,3,8,9,12,16] LOOP
   SELECT CASE WHEN n<0 THEN 'NULL::bigint[]'
       ELSE 'ARRAY[' || coalesce(string_agg(CASE WHEN i%4=0 THEN 'NULL' ELSE (i%3)::text END,',' ORDER BY i),'') || ']::bigint[]' END
       INTO a FROM generate_series(1,n) AS s(i);
   FOREACH expr IN ARRAY ARRAY[a, 'array_append('||a||',x)', 'array_prepend(x,'||a||')',
     'array_cat('||a||',ARRAY[x,NULL])', 'array_remove('||a||',x)', 'array_replace('||a||',NULL::bigint,x)',
     'array_positions('||a||',x)::bigint[]','array_sort(array_append('||a||',x))','array_reverse(array_prepend(x,'||a||'))'] LOOP
     FOREACH op IN ARRAY ARRAY[' = ANY ', ' <> ALL ', ' < ANY ', ' >= ALL '] LOOP
       cond := 'x::bigint'||op||'('||expr||')';
       EXECUTE format('SELECT count(*) FROM nums WHERE %s',cond) INTO direct;
       EXECUTE format('SELECT coalesce(sum((%s)::integer),0) FROM nums',cond) INTO hits;
       EXECUTE format('SELECT count(*) FROM (SELECT x FROM nums WHERE %1$s UNION ALL SELECT x FROM nums WHERE NOT (%1$s) UNION ALL SELECT x FROM nums WHERE (%1$s) IS NULL) s',cond) INTO split_count;
       IF direct IS DISTINCT FROM hits OR split_count <> 6 THEN RAISE EXCEPTION 'check failed %',cond; END IF;
       tested := tested+1;
     END LOOP;
   END LOOP;
 END LOOP;
 IF tested<>288 THEN RAISE EXCEPTION 'incomplete'; END IF;
 PERFORM set_config('course.checked',tested::text,false);
END $$;
SELECT current_setting('course.checked') AS checked_predicates;
