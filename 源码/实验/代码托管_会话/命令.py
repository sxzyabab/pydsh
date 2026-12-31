'识别会把变更请求绑到会话上的 shell 命令和输出'
from __future__ import annotations
lazy import json,re
lazy from .引用 import 引用工具

__all__=['命令工具']

创建命令=re.compile(r'\bgh\s+pr\s+(?:create|new)\b',re.ASCII)
引用命令=re.compile(r'\bgh\s+pr\s+(?:view|edit|checkout)\b',re.ASCII)
推送命令=re.compile(r'\bgit(?:\s+(?:-[Cc]\s+\S+|--[\w-]+(?:=\S+)?))*\s+push\b',re.ASCII)
变更请求网址规则=re.compile(r'\bhttps?://[^\s"\'<>]+?/pull/\d+(?![\w-])',re.ASCII)
自身网址行=re.compile(r'^(?:url:\s+)?(https?://[^\s"\'<>]+?/pull/\d+)/?$',re.ASCII)
自身网址成员=re.compile(r'"url"\s*:\s*"(https?://[^\s"\'<>]+?/pull/\d+)/?"',re.ASCII)
推送目标行=re.compile(r'^To (\S+)$',re.ASCII)
推送引用行=re.compile(r'^ [ +*=] (\[[^\]]+\]|\S+) +\S+ -> (\S+)(?: \(.*\))?$',re.ASCII)


class 命令工具:
    '从 shell 命令与输出收集变更请求网址和推送分支'

    @staticmethod
    def 读取命令(参数文本:object)->str|None:
        '读出 bash 或 pwsh 工具调用里的 command。参数不是 JSON 或没有字符串 command 时返回 None'
        try:
            解析=json.loads(参数文本)
        except (TypeError,ValueError):
            return None#畸形参数没有跑过命令
        if not isinstance(解析,dict):
            return None
        命令=解析.get('command')
        if not isinstance(命令,str):
            return None
        return 命令

    @staticmethod
    def 命令证据(命令:str)->dict|None:
        """这条命令和它的输出能带上什么绑定证据。
        创建优先于引用。什么都不是时返回 None"""
        创建=创建命令.search(命令) is not None
        引用表=引用工具.解析gh引用(命令)
        引用=引用命令.search(命令) is not None or len(引用表)>0
        推送=推送命令.search(命令) is not None
        if not 创建 and not 引用 and not 推送:
            return None
        点名=[]
        for 引用项 in 引用表:
            网址=引用项['url']
            if 网址 is not None and 网址 not in 点名:
                点名.append(网址)
        if 创建:
            网址来源='created'
        elif 引用:
            网址来源='referenced'
        else:
            网址来源=None
        return {'urls':网址来源,'pushes':推送,'named':点名}

    @staticmethod
    def 收集变更请求网址(文本:str)->list:
        '按首次出现的顺序收集输出里的 pull request 网址'
        结果=[]
        for 网址 in 变更请求网址规则.findall(文本):
            if 网址 not in 结果:
                结果.append(网址)
        return 结果

    @staticmethod
    def 按换行切开(文本:str)->list:
        '只按换行切开，行尾的回车算换行的一部分'
        return re.split(r'\r?\n',文本)

    @staticmethod
    def 自身变更请求网址(文本:str)->list:
        """收集 view、edit、checkout 为它所操作的变更请求打印的网址。
        `--` 之后的描述和其他字段里的链接不算"""
        结果=[]
        for 文本行 in 命令工具.按换行切开(文本):
            if 文本行=='--':
                break
            匹配=自身网址行.fullmatch(文本行.strip())
            if 匹配 is not None:
                结果.append(匹配.group(1))
        for 匹配 in 自身网址成员.finditer(文本):
            结果.append(匹配.group(1))
        去重=[]
        for 网址 in 结果:
            if 网址 not in 去重:
                去重.append(网址)
        return 去重

    @staticmethod
    def 收集推送分支(文本:str)->list:
        """读出 git push 报告为新建、更新、强推或已是最新的分支。
        每一行归属最近的 To 远端。拒绝、删除、新标签和 refs/heads/ 之外的显式引用不算"""
        结果=[]
        远端=None
        for 文本行 in 命令工具.按换行切开(文本):
            目标=推送目标行.fullmatch(文本行)
            if 目标 is not None:
                远端=目标.group(1)
                continue
            引用=推送引用行.fullmatch(文本行)
            if 远端 is None or 引用 is None:
                continue
            摘要=引用.group(1)
            目的=引用.group(2)
            if 摘要=='[new tag]':
                continue
            if 目的.startswith('refs/heads/'):
                分支=目的[len('refs/heads/'):]
            else:
                分支=目的
            if 分支.startswith('refs/'):
                continue
            if not any(推送项['remote']==远端 and 推送项['branch']==分支 for 推送项 in 结果):
                结果.append({'remote':远端,'branch':分支})
        return 结果

    @staticmethod
    def 同一变更请求网址(左:str,右:str)->bool:
        '协议、大小写、查询、片段和末尾斜杠不同仍视为同一个网页'
        return 命令工具.网址身份(左)==命令工具.网址身份(右)

    @staticmethod
    def 网址身份(网址:str)->str:
        '去掉比较时不区分的部分'
        文本=网址
        小写头=文本[:8].lower()
        if 小写头.startswith('https://'):
            文本=文本[8:]
        elif 文本[:7].lower()=='http://':
            文本=文本[7:]
        问号=文本.find('?')
        井号=文本.find('#')
        切断=-1
        if 问号>=0:
            切断=问号
        if 井号>=0 and (切断<0 or 井号<切断):
            切断=井号
        if 切断>=0:
            文本=文本[:切断]
        while 文本.endswith('/'):
            文本=文本[:-1]
        return 文本.lower()
