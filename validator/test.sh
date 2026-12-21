#!/bin/sh

# Test validation schemas against some example files

#wget 'https://api.events.ccc.de/congress/2023/schedule.xml' -O 37C3.xml
#xmlstarlet validate -e -s xsd/schedule.xml.xsd 37C3.xml

./xsd/validate_schedule_xml.sh https://api.events.ccc.de/congress/2023/schedule.xml

# local examples
for f in xsd/examples/*.xml; do ./xsd/validate_schedule_xml.sh "$f" || exit 1; done

# negative examples: each must be rejected
for f in xsd/tests/invalid/*.xml; do
  # require a validity error, so a broken schema does not count as "rejected"
  if ! xmllint --noout --schema xsd/schedule.xml.xsd "$f" 2>&1 | grep -q "fails to validate"; then
    echo "FAIL: $f is not rejected by the schema" >&2
    exit 1
  fi
  echo "OK: $f is rejected"
done
