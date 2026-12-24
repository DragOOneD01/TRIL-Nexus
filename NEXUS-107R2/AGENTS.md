# NEXUS-107R2

Revision of NEXUS-107R1 fixing reverse copy pointer indexing in
`model107.reverse_loss` (`hits` holds integer positions, so `hits[0]` replaces
`hits.index(True)`). NEXUS-107/107R1 remain read-only; the failed R1 run has no
checkpoint. Root TRIL-Nexus instructions apply.
