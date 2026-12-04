# Commerce extension

The browser extension and its bridge are maintained in the separate
[labbot-commerce checkout](../../labbot-commerce/). This link assumes the two repositories are
checked out alongside each other; consult that repository's README if your checkout is elsewhere.

UuMA owns the [native messaging host](../src/uuma/native_host/host.py) and
[commerce storage implementation](../src/uuma/commerce_store.py). The registration script is
[`bridge/register-native-host.ps1`](../../labbot-commerce/bridge/register-native-host.ps1) in the
extension repository. Check its configuration and the registered host before using it: source
checkout locations do not establish what is installed or running.

The storage code selects `LAB_DATABASE_PATH` when set, otherwise `lab.db` under
`UUMA_DATA_DIR/forge-lab-bot` (or the default local application-data directory). Verify the actual
environment before identifying or modifying a database; do not create a replacement for a migrated
or remotely owned database.
