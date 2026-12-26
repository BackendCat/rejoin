# awk -v without="0.5.0 0.4.0": leaves out the blocks for what those versions brought.
/^ *\/\/ from / { depth++; if (!skip && index(" " without " ", " " $3 " ")) skip = depth; next }
/^ *\/\/ end$/ { if (skip == depth) skip = 0; depth--; next }
!skip
