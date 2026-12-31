'启动环境：继承的进程环境之上，调用目录与 Harness 主目录的两层 .env'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os,sys
lazy from ....工具.主目录路径 import 主目录路径工具
lazy from ....工具.启动环境 import 启动环境工具
lazy from ..异常 import 启动错误
if 仅类型检查:
    from ....工具.启动环境 import 启动环境快照

__all__=['加载环境','加载分层环境','是否仅引导','解析环境文本','应用环境文件','读取环境层','引导名精确','引导名前缀','主目录层代理名']

引导名精确=set([
    'PATH','HOME','USERPROFILE','SHELL',
    'NODE_OPTIONS','NODE_PATH','NODE_EXTRA_CA_CERTS',
    'LD_PRELOAD','LD_LIBRARY_PATH','LD_AUDIT',
    'BASH_ENV','ENV','SHELLOPTS','BASHOPTS',
    'PERL5OPT','PERL5LIB','PYTHONSTARTUP','PYTHONPATH','RUBYOPT','RUBYLIB',
    'JAVA_TOOL_OPTIONS','_JAVA_OPTIONS','JDK_JAVA_OPTIONS','PYTHONHOME',
    'GIT_SSH','GIT_SSH_COMMAND','GIT_EXTERNAL_DIFF','GIT_PAGER','GIT_EDITOR',
    'GIT_ASKPASS','SSH_ASKPASS','GIT_CONFIG_GLOBAL','GIT_CONFIG_SYSTEM','GIT_CONFIG_COUNT',
    'EDITOR','VISUAL','PAGER','BROWSER',
    'DEEPSEEK_BASE_URL','DEEPSEEK_SEARCH_BASE_URL',
    'SSL_CERT_FILE','SSL_CERT_DIR',
    'HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','NO_PROXY',
    'REQUESTS_CA_BUNDLE','CURL_CA_BUNDLE','NODE_TLS_REJECT_UNAUTHORIZED',
])
引导名前缀=['DSH_','PYDSH_','XDG_','DYLD_','BASH_FUNC_']
主目录层代理名=set(['HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','NO_PROXY'])

def 加载环境(二进制名:str,目录:str|None=None,警告:可调用|None=None):
    '从 dir 加载可选的 .env'
    if 目录 is None:
        目录=os.getcwd()
    if 警告 is None:
        def 写警告(警告行:str):
            '写标准错误'
            sys.stderr.write(警告行)
        警告=写警告
    路径=os.path.join(目录,'.env')
    try:
        应用环境文件(路径)
    except FileNotFoundError:
        return#依赖已有环境
    except OSError as 错误:
        警告(f'{二进制名}：加载 .env 失败：{错误}\n')

def 是否仅引导(名:str)->bool:
    '变量是否只能来自继承的进程环境'
    大写=名.upper()
    if 大写 in 引导名精确:
        return True
    for 前缀 in 引导名前缀:
        if 大写.startswith(前缀):
            return True
    return False

def 解析环境文本(内容:str)->dict:
    '把 .env 文本解析成名→值映射（对齐 Node parseEnv 子集）'
    值表={}
    for 环境行 in 内容.splitlines():
        修剪=环境行.strip()
        if 修剪=='' or 修剪.startswith('#'):
            continue
        if 修剪.startswith('export '):
            修剪=修剪[7:].strip()
        if '=' not in 修剪:
            continue
        环境名,环境值=修剪.split('=',1)
        环境名=环境名.strip()
        环境值=环境值.strip()
        if (环境值.startswith('"') and 环境值.endswith('"')) or (环境值.startswith("'") and 环境值.endswith("'")):
            环境值=环境值[1:-1]
        值表[环境名]=环境值
    return 值表

def 应用环境文件(路径:str):
    '读取路径上的 .env 并写入尚未继承的名字'
    文件=open(路径,'r',encoding='utf-8')
    try:
        内容=文件.read()
    finally:
        文件.close()
    for 环境名,环境值 in 解析环境文本(内容).items():
        if 环境名 not in os.environ:
            os.environ[环境名]=环境值

def 读取环境层(二进制名:str,目录:str,警告:可调用,主目录:str)->dict|None:
    '解析某目录的 .env 但不应用，拒绝引导专用名。主目录层可设代理名'
    路径=os.path.join(目录,'.env')
    是主目录=os.path.abspath(目录)==主目录
    try:
        文件=open(路径,'r',encoding='utf-8')
        try:
            内容=文件.read()
        finally:
            文件.close()
    except FileNotFoundError:
        return None
    except OSError as 错误:
        警告(f'{二进制名}：加载 .env 失败：{错误}\n')
        return None
    值表=解析环境文本(内容)
    for 环境名 in 值表:
        if 是否仅引导(环境名):
            代理名=环境名.upper() in 主目录层代理名
            if 是主目录 and 代理名:
                continue
            补救=('请 export '+环境名+'，或把它放进 '+os.path.join(主目录,'.env')+'，该文件不会随仓库传播'
                if 代理名 else '请 export '+环境名+'，不要把它写进 .env 文件')
            raise 启动错误(
                二进制名+'：'+路径+' 设置了 "'+环境名+'"，只有启动环境可以设置它'
                +'（它决定本进程如何启动、代码和指令从哪里加载，或如何'
                +'到达网络）；'+补救
            )
    return {'path':路径,'values':值表}

def 加载分层环境(二进制名:str,工作目录:str|None=None,警告:可调用|None=None)->启动环境快照:
    '加载继承环境 > 调用目录 .env > Harness 主目录 .env 快照'
    if 工作目录 is None:
        工作目录=os.getcwd()
    if 警告 is None:
        def 写警告(警告行:str):
            '写标准错误'
            sys.stderr.write(警告行)
        警告=写警告
    主目录=主目录路径工具.解析主目录()
    继承=dict(os.environ)
    项目=读取环境层(二进制名,工作目录,警告,主目录)
    用户=None if 主目录==os.path.abspath(工作目录) else 读取环境层(二进制名,主目录,警告,主目录)
    for 环境层 in (项目,用户):
        if 环境层 is None:
            continue
        for 环境名,环境值 in 环境层['values'].items():
            if 环境名 not in os.environ:
                os.environ[环境名]=环境值
    各层=[{'source':'process','values':继承}]
    if 项目 is not None:
        各层.append({'source':'project-env','path':项目['path'],'values':项目['values']})
    if 用户 is not None:
        各层.append({'source':'user-env','path':用户['path'],'values':用户['values']})
    return 启动环境工具.创建启动环境快照(各层)
