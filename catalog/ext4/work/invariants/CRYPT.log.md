# CRYPT invariants log

Sources read: fs/crypto/policy.c, fname.c, hooks.c, keysetup.c, fscrypt_private.h; fs/ext4/crypto.c, symlink.c, dir.c, namei.c (lookup, htree fill), super.c (journal inode check);
include/uapi/linux/fscrypt.h; e2fsck/encrypted_files.c, pass1.c (symlink check), pass2.c (encrypted dirent checks, invalid symlink), pass3.c (lost+found), problem.c;
tests/f_bad_encryption (mkimage.sh, expect.1), f_short_encrypted_dirent (expect.1). Version dates from `git describe --contains` in the cache clones (Windows mount, not ~/csrc).

21 invariants: 19 strict, 2 lenient (003, 017). Items set aside: 2 (PR_1_ALLOCATE_ENCRYPTED_INODE_LIST, ext4_set_context:215).
Invariants 004-013 (policy validity) come from fs/crypto/policy.c, which the kernel-checks scan does not cover (fscrypt_warn, not an error macro); they have no list item.

Class not settled:
- 003 (unrecognized context version): kernel refuses key setup (-EINVAL) but allows lookup/unlink; e2fsck treats it as valid. Written lenient.
- 004-013 (unsupported policy): kernel refuses key setup, allows lookup/unlink via allow_unsupported; e2fsck does not check. Written strict.
- 001: kernel refuses access, e2fsck fix is lossless (clears the flag). Written strict (kernel).

Not written (belong to other areas): `ext4/super.c` journal inode with `IS_ENCRYPTED` (-EFSCORRUPTED; case EXT4-CRYPT-031, test f_badjour_encrypted); s_encryption_level mount refusal (EXT4-CRYPT-003).
The debugfs in v1.47.4 has no `fscrypt.` xattr name prefix (tests/f_bad_encryption/mkimage.sh needs a patched debugfs); `break` states this.
Since for 004/005 is the first version where I saw the check (v4.6 keyinfo/policy); an earlier ext4-internal form was not searched. 017 since is a tag name `v1.43-WIP-2016-03-15` from git describe.
No ledger candidates written.
