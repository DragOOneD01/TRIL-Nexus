# NEXUS-108R1

Revision of NEXUS-108 fixing the module-level `forward_loss` import
(`model108` defines it as a method on Factor108/Flat108, not a module function).
NEXUS-108 remains read-only; failed run had no training output. Root
TRIL-Nexus instructions apply.
