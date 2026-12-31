'私有 shell 生命周期文件；普通输出从不授权终端回收'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os,re#路径与状态解析
lazy from dataclasses import dataclass as 数据类
lazy from ..子进程.类型 import 进程环境
lazy from ...存储.临时目录 import 临时目录工具
if 仅类型检查:
    from ..子进程 import 终端启动规格

__all__=('命令活动','准备命令活动',)

@数据类(frozen=True)
class 命令活动观测:
    '一次 shell 活动读数。只在本包里用点号'
    状态:str
    修订:int

状态模式=re.compile(r'^(\d+):(\d+):(idle|busy)\n?\Z')

def 单引号(原文:str)->str:
    '单引号 shell 转义'
    return "'"+原文.replace("'","'\\''")+"'"

class 命令活动:
    '一次普通交互 shell 的可选启动集成与修订跟踪'
    def __init__(自身,目录:str,参数表:list,环境:进程环境):
        '记下私有目录、启动参数与环境'
        自身.目录=目录
        自身.参数表=参数表
        自身.环境=环境
        自身.修订=0
        自身.观察记录=''#上次读到的状态文件
        自身.失效记录=None#投递前的状态文件
        自身.状态='unknown'

    def 失效(自身):
        '在投递输入或前台信号前使提示证据失效'
        自身.失效记录=自身._读取状态文件()
        自身.修订+=1
        自身.状态='unknown'

    def 检查(自身,进程号:int)->命令活动观测:
        '读取最新顶层 shell 跃迁'
        记录=自身._读取状态文件()
        if 记录!=自身.观察记录:
            自身.观察记录=记录
            自身.修订+=1
        匹配=状态模式.match(记录)
        if 记录==自身.失效记录 or 匹配 is None or 匹配.group(1)!=str(进程号):#失效过，或不是这个壳
            自身.状态='unknown'
        else:
            自身.状态=匹配.group(3)
        return 命令活动观测(自身.状态,自身.修订)

    def 拆除(自身):
        '进程静止后删除私有启动与状态文件'
        for 所在目录,目录表,文件表 in os.walk(自身.目录,topdown=False):#先文件后目录
            for 文件名 in 文件表:
                try:
                    os.unlink(os.path.join(所在目录,文件名))
                except OSError:
                    pass
            for 目录名 in 目录表:
                try:
                    os.rmdir(os.path.join(所在目录,目录名))
                except OSError:
                    pass
        try:
            os.rmdir(自身.目录)
        except OSError:
            pass

    def _读取状态文件(自身)->str:
        try:
            with open(os.path.join(自身.目录,'state'),'r',encoding='utf-8') as 文件:
                return 文件.read()
        except OSError:
            return ''

def 准备命令活动(规格:终端启动规格,环境:进程环境,平台:str)->命令活动|None:
    '为普通、非登录交互启动准备可选的 Bash 或 Zsh 集成'
    #只接普通交互 bash/zsh；Windows 和复杂 argv 不做
    if 规格.观测命令活动 is not True or 平台=='win32':
        return None
    参数表=list(规格.参数)
    if len(参数表)!=2 or 参数表[1]!='-i':
        return None
    壳名=os.path.basename(参数表[0])
    if 壳名!='bash' and 壳名!='zsh':
        return None
    目录=临时目录工具.开临时目录('shell')
    状态=单引号(os.path.join(目录,'state'))
    守卫=单引号(os.path.join(目录,'guards'))
    try:
        if 壳名=='bash':
            配置=os.path.join(目录,'bashrc')
            with open(配置,'x',encoding='utf-8') as 文件:#x 独占创建，避免盖住已有 rc
                文件.write('\n'.join([#片段
                    '[[ ! -r ~/.bashrc ]] || builtin source ~/.bashrc',
                    'if (( BASH_VERSINFO[0] > 4 || (BASH_VERSINFO[0] == 4 && BASH_VERSINFO[1] >= 4) )) && [[ ! $(declare -p PROMPT_COMMAND PS0 2>/dev/null) =~ declare\\ -[^[:space:]]*r ]]; then',
                    '  __dsh_shell_pid=$BASHPID; __dsh_shell_sequence=0',
                    '  __dsh_shell_idle() {',
                    '    local result=$?',
                    '    if [[ $BASHPID == "$__dsh_shell_pid" ]]; then',
                    '      (( ++__dsh_shell_sequence ))',
                    '      local activity=idle',
                    f'      builtin trap -p >| {守卫}',
                    f'      [[ ! -s {守卫} ]] || activity=unknown',
                    f'      builtin printf \'%s:%s:%s\\n\' "$BASHPID" "$__dsh_shell_sequence" "$activity" >| {状态}',
                    '    fi',
                    '    return "$result"',
                    '  }',
                    '  if [[ $(declare -p PROMPT_COMMAND 2>/dev/null) == "declare -a "* ]]; then',
                    '    PROMPT_COMMAND+=(__dsh_shell_idle)',
                    '  else',
                    '    PROMPT_COMMAND="${PROMPT_COMMAND}"$\'\\n\'"__dsh_shell_idle"',
                    '  fi',
                    f'  PS0+={单引号(f"$(builtin printf \'%s:%s:busy\' \"$__dsh_shell_pid\" \"$__dsh_shell_sequence\" >| {状态})")}',
                    'fi',
                    '',
                ]))
            return 命令活动(目录,[参数表[0],'--rcfile',配置,'-i'],环境)
        #zsh 把启动目录当成 ZDOTDIR，原值写进 .zshenv
        with open(os.path.join(目录,'.zshenv'),'x',encoding='utf-8') as 文件:
            原点=环境.取值('ZDOTDIR')
            文件.write('\n'.join([#片段
                'unset ZDOTDIR' if 原点 is None else f'ZDOTDIR={单引号(原点)}',
                '[[ ! -r ${ZDOTDIR:-$HOME}/.zshenv ]] || builtin source "${ZDOTDIR:-$HOME}/.zshenv"',
                'typeset -g __dsh_shell_pid=$$ __dsh_shell_sequence=0',
                '__dsh_shell_activity() {',
                '  (( ZSH_SUBSHELL == 0 && $$ == __dsh_shell_pid )) || return',
                '  (( ++__dsh_shell_sequence ))',
                f'  builtin printf \'%s:%s:%s\\n\' "$$" "$__dsh_shell_sequence" "$1" >| {状态}',
                '  return 0',
                '}',
                '__dsh_shell_idle() {',
                f'  {{ builtin trap; zle -F; }} >| {守卫}',
                '  if [[ $CONTEXT != start || -n $BUFFER ]]; then __dsh_shell_activity busy',
                f'  elif [[ -s {守卫}'+' || -n ${(k)functions[(I)TRAP*]} ]]; then __dsh_shell_activity unknown',
                '  else __dsh_shell_activity idle; fi',
                '}',
                '__dsh_shell_busy() { __dsh_shell_activity busy }',
                '__dsh_shell_init() {',
                '  autoload -Uz add-zle-hook-widget add-zsh-hook',
                '  add-zle-hook-widget line-init __dsh_shell_idle',
                '  add-zle-hook-widget line-finish __dsh_shell_busy',
                '  add-zsh-hook preexec __dsh_shell_busy',
                '  precmd_functions=(${precmd_functions:#__dsh_shell_init})',
                '}',
                'typeset -ga precmd_functions',
                'precmd_functions+=(__dsh_shell_init)',
                '',
            ]))
        条目=list(环境.项)
        条目.append(('ZDOTDIR',目录))
        return 命令活动(目录,参数表,进程环境(tuple(条目)))
    except (OSError,UnicodeError):
        命令活动(目录,[],进程环境(())).拆除()
        raise
