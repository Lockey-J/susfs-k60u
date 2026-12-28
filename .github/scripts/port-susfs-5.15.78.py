#!/usr/bin/env python3
"""Port the SUSFS gki-android13-5.15-dev patch onto a 5.15.78 kernel tree.

The upstream patch targets newer 5.15.x and three areas of the 5.15.78 tree
(commit 0382289e12ab) differ enough that `git apply --reject` leaves hunks
behind: kernel/sys.c, fs/proc/task_mmu.c, fs/namei.c, fs/namespace.c.

Usage: python3 port-susfs-5.15.78.py <common-kernel-dir>
"""
import pathlib
import sys

ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")


def patch_file(path, old, new, tag):
    p = ROOT / path
    s = p.read_text(encoding="utf-8")
    n = s.count(old)
    if n != 1:
        sys.exit(f"[FAIL] {tag}: anchor found {n} times (expected 1)")
    p.write_text(s.replace(old, new), encoding="utf-8", newline="\n")
    print("[OK]", tag)


# 1) kernel/sys.c: ksu_handle_setresuid hook (5.15.78 has no ruid_new line)
patch_file(
    "kernel/sys.c",
    "\tkuid_t kruid, keuid, ksuid;\n\n\tkruid = make_kuid(ns, ruid);",
    "\tkuid_t kruid, keuid, ksuid;\n\n"
    "#ifdef CONFIG_KSU_SUSFS\n"
    "\t(void)ksu_handle_setresuid(ruid, euid, suid);\n"
    "#endif\n\n"
    "\tkruid = make_kuid(ns, ruid);",
    "kernel/sys.c ksu_handle_setresuid",
)

# 2) fs/proc/task_mmu.c: susfs_def.h include (5.15.78 has no trace/hooks/mm.h)
patch_file(
    "fs/proc/task_mmu.c",
    "#include <linux/pkeys.h>\n",
    "#include <linux/pkeys.h>\n"
    "#if defined(CONFIG_KSU_SUSFS_SUS_KSTAT) || defined(CONFIG_KSU_SUSFS_SUS_MAP) || defined(CONFIG_KSU_SUSFS_OPEN_REDIRECT)\n"
    "#include <linux/susfs_def.h>\n"
    "#endif\n",
    "fs/proc/task_mmu.c susfs_def include",
)

# 3) fs/proc/task_mmu.c: show_smap SUS_MAP (5.15.78 has no vma_pages check here)
patch_file(
    "fs/proc/task_mmu.c",
    "static int show_smap(struct seq_file *m, void *v)\n"
    "{\n"
    "\tstruct vm_area_struct *vma = v;\n"
    "\tstruct mem_size_stats mss;\n\n"
    "\tmemset(&mss, 0, sizeof(mss));",
    "static int show_smap(struct seq_file *m, void *v)\n"
    "{\n"
    "\tstruct vm_area_struct *vma = v;\n"
    "\tstruct mem_size_stats mss;\n\n"
    "#ifdef CONFIG_KSU_SUSFS_SUS_MAP\n"
    "\tif (vma->vm_file) {\n"
    "\t\tif (SUSFS_IS_INODE_SUS_MAP(file_inode(vma->vm_file)))\n"
    "\t\t\treturn 0;\n"
    "\t}\n"
    "#endif // #ifdef CONFIG_KSU_SUSFS_SUS_MAP\n\n"
    "\tmemset(&mss, 0, sizeof(mss));",
    "fs/proc/task_mmu.c show_smap SUS_MAP",
)

# 4) fs/namei.c: __lookup_hash SUS_PATH tail (5.15.78 has no lookup_one_qstr_excl)
patch_file(
    "fs/namei.c",
    "\tdentry = d_alloc(base, name);\n"
    "#ifdef CONFIG_KSU_SUSFS_SUS_PATH\n"
    "retry:\n"
    "#endif // #ifdef CONFIG_KSU_SUSFS_SUS_PATH\n"
    "\tif (unlikely(!dentry))\n"
    "\t\treturn ERR_PTR(-ENOMEM);\n\n"
    "\told = dir->i_op->lookup(dir, dentry, flags);\n"
    "\tif (unlikely(old)) {\n"
    "\t\tdput(dentry);\n"
    "\t\tdentry = old;\n"
    "\t}\n"
    "\treturn dentry;\n"
    "}",
    "\tdentry = d_alloc(base, name);\n"
    "#ifdef CONFIG_KSU_SUSFS_SUS_PATH\n"
    "retry:\n"
    "#endif // #ifdef CONFIG_KSU_SUSFS_SUS_PATH\n"
    "\tif (unlikely(!dentry))\n"
    "\t\treturn ERR_PTR(-ENOMEM);\n\n"
    "\told = dir->i_op->lookup(dir, dentry, flags);\n"
    "\tif (unlikely(old)) {\n"
    "\t\tdput(dentry);\n"
    "\t\tdentry = old;\n"
    "\t}\n"
    "#ifdef CONFIG_KSU_SUSFS_SUS_PATH\n"
    "\tif (unlikely(dentry) && !IS_ERR(dentry) && dentry->d_inode && !found_sus_path && susfs_is_inode_sus_path(dentry->d_inode)) {\n"
    "\t\tif (d_in_lookup(dentry))\n"
    "\t\t\td_lookup_done(dentry);\n"
    "\t\tif (!(flags & LOOKUP_RCU))\n"
    "\t\t\tdput(dentry);\n"
    "\t\tdentry = d_alloc(base, &susfs_fake_qstr_name);\n"
    "\t\tfound_sus_path = true;\n"
    "\t\tgoto retry;\n"
    "\t}\n"
    "#endif // #ifdef CONFIG_KSU_SUSFS_SUS_PATH\n"
    "\treturn dentry;\n"
    "}",
    "fs/namei.c __lookup_hash SUS_PATH",
)

# 5) fs/namespace.c: susfs_def.h include (5.15.78 has no trace/hooks/blk.h)
patch_file(
    "fs/namespace.c",
    "#include <linux/mnt_idmapping.h>\n\n#include \"pnode.h\"",
    "#include <linux/mnt_idmapping.h>\n"
    "#ifdef CONFIG_KSU_SUSFS\n"
    "#include <linux/susfs_def.h>\n"
    "#endif\n\n"
    "#include \"pnode.h\"",
    "fs/namespace.c susfs_def include",
)

# 6) fs/namespace.c: SUS_MOUNT externs + CL_COPY_MNT_NS
patch_file(
    "fs/namespace.c",
    "/* Maximum number of mounts in a mount namespace */",
    "#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT\n"
    "extern bool susfs_is_current_ksu_domain(void);\n"
    "extern struct static_key_true susfs_is_sdcard_android_data_not_decrypted;\n\n"
    "#define CL_COPY_MNT_NS BIT(25) /* used by copy_mnt_ns() */\n"
    "#endif\n\n"
    "/* Maximum number of mounts in a mount namespace */",
    "fs/namespace.c CL_COPY_MNT_NS externs",
)

# 7) fs/exec.c: the SUSFS exec patch calls ksu_setup_preinit_file() /
#    ksu_preinit_handle_post_execveat() unless KSU_NO_PREINIT is defined.
#    fs/exec.c is compiled without the KSU ccflags, and the preinit runner
#    needs generated uapi headers, so disable those preinit hooks here.
exec_c = ROOT / "fs/exec.c"
s = exec_c.read_text(encoding="utf-8")
needle = "#ifndef KSU_NO_PREINIT"
count = s.count(needle)
if count < 2:
    sys.exit(f"[FAIL] fs/exec.c: expected >=2 '{needle}' guards, found {count}")
exec_c.write_text(s.replace(needle, "#if 0 /* preinit hooks disabled for GKI build */"), encoding="utf-8", newline="\n")
print(f"[OK] fs/exec.c preinit guards disabled ({count})")
print("All 5.15.78 SUSFS ports applied.")
