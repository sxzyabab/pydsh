'面板状态用的字典字段，以及宿主配置的缺省值和分支前缀校验'
from __future__ import annotations
__all__=['默认配置','判断分支前缀合法','工作树记录名']

工作树记录名='plugin:client-ui-forge/worktree'
默认配置={
    'gitCommand':'git',
    'gitTimeoutMs':10000,
    'graceMs':1000,
    'maxOutputBytes':1048576,
    'readinessTimeoutMs':15000,
    'maxBranches':50,
    'worktreePrefix':'dsh-',
    'maxDiffBytes':8388608,
    'maxUntrackedFiles':100,
    'maxCachedDiffBytes':16777216,
}


def 判断分支前缀合法(前缀:str)->bool:
    '前缀接上十六进制之后仍是 Git 接受的分支名'
    名称=前缀+'0'
    if 名称.startswith('-') or '..' in 名称 or '@{' in 名称:
        return False
    for 字符 in 名称:
        if 字符<=' ' or 字符=='\x7f' or 字符 in '~^:?*[\\':
            return False
    for 路径段 in 名称.split('/'):
        if len(路径段)==0 or 路径段.startswith('.') or 路径段.endswith('.lock'):
            return False
    return True
