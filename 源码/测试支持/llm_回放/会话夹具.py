'会话快照夹具的解析与再编码：投影行补序号、按当前格式目录迁移'
from __future__ import annotations
lazy import json,re
lazy from ...内核.会话 import 会话格式版本
lazy from ...会话.会话格式目录 import 会话格式目录#快照恢复用当前目录
lazy from ...会话.会话格式 import 会话格式不支持迁移错误
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from .异常 import 回放错误

__all__=[
    '会话令牌模式','会话夹具工具',
]

打包块行类型=frozenset(['text-chunks','reasoning-chunks','tool-call-chunks'])
工具令牌='{{tools}}'
工作目录令牌模式=re.compile(r'^\{\{cwd\}\}(?:/|\Z)')
会话令牌模式=re.compile(r'\{\{session:([1-9]\d*)\}\}',re.ASCII)#{{session:N}}
已发布行模式=re.compile(r'^released Session row (\d+)',re.ASCII)
事件序号模式=re.compile(r'Session event (\d+)',re.ASCII)
序位置模式=re.compile(r' at seq (\d+)',re.ASCII)
继承切口模式=re.compile(r'inherited Session cut (\d+)',re.ASCII)

if 会话格式目录.当前版本!=会话格式版本:#导入时就拒绝目录和会话包不一致
    raise 回放错误(#与上游模块装载时的检查同一句
        f'llm-replay：格式目录 v{会话格式目录.当前版本} '
        +f'与 Session v{会话格式版本} 不一致',
    )

class 会话夹具工具:
    '投影快照夹具的规范化、解码迁移与再编码。解析结果与事件都是落盘记录，保持原始键'

    @staticmethod
    def 规范化投影头(头:dict)->dict:
        '在物理校验前物化仅 fixture 的头省略与令牌'
        归一=dict(头)
        if 头.get('version')==0 and 'delegationDepth' not in 头:
            归一['delegationDepth']=0
        cwd=头.get('cwd')
        if isinstance(cwd,str) and 工作目录令牌模式.match(cwd):
            归一['cwd']=cwd.replace('{{cwd}}','/dsh-snapshot-cwd')
        return 归一

    @staticmethod
    def 规范化投影行(源:dict)->dict:
        '省略精确请求工具伴随令牌，并为校验物化投影工具名'
        记录=dict(源)
        if 记录.get('type')!='request/header':
            return 记录
        数据=记录.get('data')
        if not isinstance(数据,dict):
            return 记录
        头=数据.get('header')
        if not isinstance(头,dict):
            return 记录
        工具=头.get('tools')
        归一头=dict(头)
        if 工具==工具令牌:
            归一头.pop('tools',None)
        elif isinstance(工具,list) and len(工具)>0 and all(isinstance(名,str) and 名!='' for 名 in 工具):
            归一头['tools']=[{'name':名,'description':'','parameters':{}} for 名 in 工具]
        else:
            return 记录
        记录['data']={**数据,'header':归一头}
        return 记录

    @staticmethod
    def 恢复投影请求头(目标:dict,源:dict)->dict:
        '恢复仅为满足已发布格式校验而物化的 fixture 令牌'
        目标数据=目标.get('data') if isinstance(目标.get('data'),dict) else {}
        源数据=源.get('data') if isinstance(源.get('data'),dict) else {}
        目标头=目标数据.get('header') if isinstance(目标数据.get('header'),dict) else {}
        源头=源数据.get('header') if isinstance(源数据.get('header'),dict) else {}
        源工具=源头.get('tools')
        if 源工具!=工具令牌:
            return 目标
        return {
            **目标,
            'data':{
                **目标数据,
                'header':{**目标头,'tools':源工具},
            },
        }

    @staticmethod
    def 物理行基数(行:dict)->int:
        '返回一个物理行对确定性序号补全贡献多少逻辑事件'
        if 行.get('type') not in 打包块行类型:
            return 1
        数据=行.get('data')
        if not isinstance(数据,dict):
            return 1
        载荷=数据.get('args' if 行.get('type')=='tool-call-chunks' else 'texts')
        return len(载荷) if isinstance(载荷,list) and len(载荷)>0 else 1

    @staticmethod
    def 格式错误(错误:Exception,头行:int,行号表:list,事件行号:list,物理行:int|None=None)->Exception:
        '附加最近物理源行，同时保留不支持迁移的分类'
        细节=错误.args[0] if 错误.args else str(错误)
        原因=错误.__cause__
        定位=原因.args[0] if isinstance(原因,BaseException) and 原因.args else 细节
        已发布行=已发布行模式.match(str(定位))
        事件=(事件序号模式.search(str(定位))
            or 序位置模式.search(str(定位))
            or 继承切口模式.search(str(定位)))
        if 物理行 is not None:
            行号=行号表[物理行]
        elif 已发布行 is not None:
            下标=int(已发布行.group(1))
            行号=行号表[下标] if 下标<len(行号表) else 头行
        elif 事件 is None:
            行号=头行
        else:
            下标=int(事件.group(1))
            行号=事件行号[下标] if 下标<len(事件行号) else 头行
        消息=f'session snapshot line {行号}: {细节}'
        if isinstance(错误,会话格式不支持迁移错误):
            return 会话格式不支持迁移错误(消息,错误)
        包装=回放错误(消息)
        包装.__cause__=错误
        return 包装

    @staticmethod
    def 物化解析会话夹具(制品:dict,源头:dict)->dict:
        '从已迁移制品物化公共回放视图'
        头=制品['header']
        return {
            'id':头['id'],
            'createdAt':头['createdAt'],
            'inheritedEventCount':int(制品['inheritedEventCount']),
            'events':list(制品['events']),
            'artifact':制品,
            'sourceHeader':源头,
        }

    @staticmethod
    def 解析会话夹具(文本:str)->dict:
        '解析、补全、解码并迁移一个投影快照制品，不写回其源'
        头行号=None
        源头=None
        恢复器=None
        行号表=[]
        事件行号=[]
        体种=None
        下一序号=0
        for 索引,行 in enumerate(文本.splitlines()):
            if 行.strip()=='':
                continue
            try:
                值=json.loads(行)
            except json.JSONDecodeError as 错误:
                raise 回放错误(f'会话快照第 {索引+1} 行不是合法 JSON') from 错误
            if not isinstance(值,dict):
                raise 回放错误(f'会话快照第 {索引+1} 行必须是 JSON 对象')
            行号=索引+1

            #头行交给当前格式目录建恢复器。创建失败就指回这一行
            if 恢复器 is None:
                头行号=行号
                源头=值
                try:
                    恢复器=会话格式目录.创建恢复(
                        会话夹具工具.规范化投影头(值),
                        {'recovery':'strict','validation':'current'},#当前目录只认当前格式
                    )
                except Exception as 错误:
                    raise 会话夹具工具.格式错误(错误,行号,[],[])
                continue

            #正文必须全是投影行或全是完整行。投影行补上序号和时间
            记录=会话夹具工具.规范化投影行(值)
            打包=记录.get('type') in 打包块行类型
            序号键='seq0' if 打包 else 'seq'
            时间键='time0' if 打包 else 'time'
            有序号=序号键 in 记录
            有时间=时间键 in 记录
            if 有序号!=有时间:
                raise 回放错误(
                    f'session snapshot line {行号} must contain both '
                    +f'{序号键} and {时间键}, or neither'
                )
            当前体种='complete' if 有序号 else 'projected'
            if 体种 is not None and 当前体种!=体种:
                raise 回放错误(f'会话快照第 {行号} 行不能混用投影行和完整正文行')
            体种=当前体种
            if 当前体种=='projected':
                记录[序号键]=下一序号
                记录[时间键]=0
            基数=会话夹具工具.物理行基数(记录)
            行号表.append(行号)
            事件行号.extend([行号]*基数)
            下一序号+=基数

            #这一物理行解码失败时，带上它贡献的事件所在行号
            try:
                恢复器.解码行(记录)
            except Exception as 错误:
                raise 会话夹具工具.格式错误(错误,头行号,行号表,事件行号,len(行号表)-1)

        #恢复收尾失败同样指回物理行。缺头则整份拒绝
        if 恢复器 is None or 源头 is None or 头行号 is None:
            raise 回放错误('会话快照必须以会话头开始')
        try:
            return 会话夹具工具.物化解析会话夹具(恢复器.完成(),源头)
        except Exception as 错误:
            raise 会话夹具工具.格式错误(错误,头行号,行号表,事件行号)

    @staticmethod
    def 编码当前会话快照夹具(文本:str,已解析:dict)->str:
        '编码一个已迁移 fixture 同时保留投影 cwd 与请求工具令牌'
        制品=已解析['artifact']
        头=dict(会话格式目录.编码当代头(制品['header'],制品['inheritedEventCount']))
        源cwd=已解析['sourceHeader'].get('cwd')
        if isinstance(源cwd,str) and 工作目录令牌模式.match(源cwd):
            头['cwd']=源cwd
        源请求=[json.loads(行) for 行 in 文本.splitlines() if 行.strip()!=''][1:]
        源请求=[行 for 行 in 源请求 if isinstance(行,dict) and 行.get('type')=='request/header']
        请求游标=0
        输出行=[紧凑json编码(头)]
        for 事件 in 已解析['events']:
            已编码=会话格式目录.编码当代事件(事件)
            if 事件['type']!='request/header':
                输出行.append(紧凑json编码(已编码))
                continue
            源=源请求[请求游标]
            请求游标+=1
            输出行.append(紧凑json编码(会话夹具工具.恢复投影请求头(已编码,源)))
        输出='\n'.join(输出行)
        return 输出+('\n' if 文本.endswith('\n') else '')

    @staticmethod
    def 准备会话快照夹具供比较(文本:str)->str:
        '在内存中把一个持久或投影快照 fixture 转为当前物理格式，供期望输出比较'
        已解析=会话夹具工具.解析会话夹具(文本)
        return 会话夹具工具.编码当前会话快照夹具(文本,已解析)

    @staticmethod
    def 解析会话日志(文本:str)->list:
        '将会话 .jsonl 缓冲解析为事件列表（经格式目录 创建恢复 迁移）'
        return 会话夹具工具.解析会话夹具(文本)['events']

    @staticmethod
    def 解析会话头(文本:str)->dict:
        '从 JSONL 头读取回放身份与排序事实'
        已解析=会话夹具工具.解析会话夹具(文本)
        return {
            'id':已解析['id'],
            'createdAt':已解析['createdAt'],
            'inheritedEventCount':已解析['inheritedEventCount'],
        }

