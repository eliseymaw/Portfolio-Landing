-- Fresh in-memory database. Each function call is one atomic statement.
CREATE TABLE feed_head (
  partner text PRIMARY KEY, revision bigint NOT NULL, digest bytea NOT NULL
);
CREATE TABLE price (
  partner text, market text, sku text, currency text NOT NULL,
  minor bigint NOT NULL CHECK (minor > 0),
  PRIMARY KEY (partner, market, sku)
);

CREATE FUNCTION apply_patch(doc jsonb) RETURNS TABLE(result text, price_writes int)
LANGUAGE plpgsql AS $$
DECLARE
  source_id text := doc->>'partner';
  rev bigint;
  items jsonb := doc->'offers';
  offer jsonb;
  fingerprint bytea;
BEGIN
  IF jsonb_typeof(doc) IS DISTINCT FROM 'object' THEN
    RETURN QUERY SELECT 'invalid_envelope', 0; RETURN;
  END IF;
  IF NOT doc ?& ARRAY['partner','revision','offers'] OR
     doc - ARRAY['partner','revision','offers'] <> '{}'::jsonb THEN
    RETURN QUERY SELECT 'invalid_envelope', 0; RETURN;
  END IF;
  IF jsonb_typeof(doc->'partner') IS DISTINCT FROM 'string' OR
     source_id !~ '^[A-Z0-9][A-Z0-9_-]{0,39}$' THEN
    RETURN QUERY SELECT 'invalid_partner', 0; RETURN;
  END IF;
  IF jsonb_typeof(doc->'revision') IS DISTINCT FROM 'number' OR
     doc->>'revision' !~ '^[1-9][0-9]{0,18}$' THEN
    RETURN QUERY SELECT 'invalid_revision', 0; RETURN;
  END IF;
  IF (doc->>'revision')::numeric > 9223372036854775807 THEN
    RETURN QUERY SELECT 'invalid_revision', 0; RETURN;
  END IF;
  rev := (doc->>'revision')::bigint;
  IF jsonb_typeof(items) IS DISTINCT FROM 'array' OR items = '[]'::jsonb THEN
    RETURN QUERY SELECT 'empty_or_missing_offers', 0; RETURN;
  END IF;
  FOR offer IN SELECT value FROM jsonb_array_elements(items) LOOP
    IF jsonb_typeof(offer) IS DISTINCT FROM 'object' THEN
      RETURN QUERY SELECT 'invalid_offer', 0; RETURN;
    END IF;
    IF NOT offer ?& ARRAY['market','sku','currency','price'] OR
       offer - ARRAY['market','sku','currency','price'] <> '{}'::jsonb THEN
      RETURN QUERY SELECT 'invalid_offer', 0; RETURN;
    END IF;
    IF ((offer->>'market', offer->>'currency') IN
        (('FR','EUR'), ('BE','EUR'), ('CH','CHF'))) IS NOT TRUE THEN
      RETURN QUERY SELECT 'market_currency_mismatch', 0; RETURN;
    END IF;
    IF jsonb_typeof(offer->'sku') IS DISTINCT FROM 'string' OR
       offer->>'sku' !~ '^[A-Z0-9][A-Z0-9_-]{0,39}$' THEN
      RETURN QUERY SELECT 'invalid_sku', 0; RETURN;
    END IF;
    IF jsonb_typeof(offer->'price') IS DISTINCT FROM 'string' OR
       offer->>'price' !~ '^(0|[1-9][0-9]{0,8})[.][0-9]{2}$' OR offer->>'price' = '0.00' THEN
      RETURN QUERY SELECT 'invalid_price', 0; RETURN;
    END IF;
  END LOOP;
  IF EXISTS (SELECT 1 FROM jsonb_array_elements(items) e
             GROUP BY e->>'market', e->>'sku' HAVING count(*) > 1) THEN
    RETURN QUERY SELECT 'duplicate_market_sku', 0; RETURN;
  END IF;
  SELECT sha256(convert_to(jsonb_agg(e ORDER BY e->>'market', e->>'sku')::text, 'UTF8'))
    INTO fingerprint FROM jsonb_array_elements(items) e;

  -- Advance the revision only for a newer patch. Downstream errors roll it back.
  INSERT INTO feed_head VALUES (source_id, rev, fingerprint)
    ON CONFLICT (partner) DO UPDATE SET revision=excluded.revision, digest=excluded.digest
    WHERE feed_head.revision < excluded.revision;
  IF NOT FOUND THEN
    RETURN QUERY SELECT CASE WHEN h.revision > rev THEN 'stale_revision'
      WHEN h.digest = fingerprint THEN 'replay' ELSE 'revision_conflict' END, 0
      FROM feed_head h WHERE h.partner=source_id;
    RETURN;
  END IF;

  INSERT INTO price
    SELECT source_id, r.market, r.sku, r.currency, replace(r.price, '.', '')::bigint
    FROM jsonb_to_recordset(items) r(market text, sku text, currency text, price text)
    ON CONFLICT (partner, market, sku) DO UPDATE
    SET currency=excluded.currency, minor=excluded.minor
    WHERE (price.currency, price.minor) IS DISTINCT FROM (excluded.currency, excluded.minor);
  GET DIAGNOSTICS price_writes = ROW_COUNT;
  result := 'applied';
  RETURN NEXT;
END
$$;
