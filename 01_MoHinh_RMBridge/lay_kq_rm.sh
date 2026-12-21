#!/bin/bash
# Dung: bash lay_kq_rm.sh <TEN_KICH_BAN>  -> chep eigen.lst cua du an RM CDV_SHM vao RM_ketqua, in 12 tan so
P="/c/Users/ADMIN/OneDrive/Documents/Bentley/RM/CDV_SHM/(DefaultSchedule)/eigen.lst"
O="$(dirname "$0")/RM_ketqua"; mkdir -p "$O"; cp "$P" "$O/$1_eigen.lst"
awk '/MASS PARTICIPATION FACTORS \[Internal/{f=1} f&&/^ +[0-9]+ +[0-9.]+E/{printf "%s ",$NF; n++} n==12{exit}' "$O/$1_eigen.lst"; echo
grep -E "^ +1091 +-?[0-9]+.[0-9]+ +-?[0-9]+.[0-9]+" "$O/$1_eigen.lst" | head -1 | awk '{print "uy_giua_nhip_mm=" $3}'
