'终端调用的读取。外壳调用与终端发送共用一张卡，后台与溢出不进卡'
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from enum import StrEnum
lazy from ....工具 import 工作区路径
lazy from ....工具输出 import 溢出策略
lazy from .工具块 import 工具块读取

__all__=['调用种类','终端调用','终端卡片','终端读取']

点点段=re.compile(r'(?:^|[/\\])\.\.?(?:[/\\]|$)')
unc形=re.compile(r'^[/\\]{2}([^/\\]+)[/\\]+([^/\\]+)')
有根形=re.compile(r'^[/\\]')
盘符形=re.compile(r'^[A-Za-z]:')
信号标记=re.compile(r'\n\[killed by signal: ([^\]\n]+)\]$')
退出标记=re.compile(r'\n\[exit code: (-?\d+|null)\]$')

外壳调用名=('bash','pwsh')
发送调用名='terminal_send'
未传=object()#退出码与信号用这个区分缺席、None 与具体值
发送空文本='（发送输入）'
发送说明前缀='终端 '


class 调用种类(StrEnum):
    '一次终端类调用是哪一种'
    外壳='shell'
    发送='terminal-send'


@数据类(frozen=True)
class 终端调用:
    '''一次终端类调用的只读形状。

    发送种类下命令是用户要写进去的那段文本，说明是「终端 <会话标识>」；
    持久只对外壳有意义：没有描述的外壳调用就是持久外壳。'''
    种类:调用种类
    命令:str
    说明:str|None
    工作目录:str|None
    会话标识:str|None
    持久:bool
    后台:bool

    def 是发送(自身)->bool:
        '终端发送不是执行命令，结果里没有退出码'
        return 自身.种类 is 调用种类.发送


@数据类(frozen=True)
class 终端卡片:
    '''一张终端卡的全部材料。

    退出码与信号各自三态：未传表示不适用，None 表示适用但没有，
    具体值是终端给的答复。'''
    调用:终端调用
    工作目录:str|None
    运行中:bool
    输出:str|None
    退出码:object=未传
    信号:object=未传

    def 计算份额(自身)->dict:
        '交给 终端块 的份额。键名是内容块的组件协议原文'
        份额={
            'cwd':自身.工作目录,
            'output':自身.输出,
            'running':自身.运行中,
            'command':自身.调用.命令,
        }
        if 自身.调用.说明 is not None:
            份额['description']=自身.调用.说明
        if 自身.调用.后台:
            份额['background']=True
        if 自身.退出码 is not 未传:
            份额['exitCode']=自身.退出码
        if 自身.信号 is not 未传:
            份额['signal']=自身.信号
        return 份额

    def 是失败(自身)->bool:
        '非运行，且退出码非零或有信号'
        if 自身.运行中:
            return False
        if 自身.信号 is not 未传:
            return True
        if 自身.退出码 is 未传:
            return False
        return 自身.退出码 is not None and 自身.退出码!=0

    def 计算退出文字(自身)->str|None:
        '前台失败才有角标。运行、后台或成功为 None'
        if 自身.调用.后台:
            return None
        if not 自身.是失败():
            return None
        if 自身.信号 is not 未传:
            return '信号 '+str(自身.信号)
        if 自身.退出码 is None:
            return '未正常退出'
        return '退出码 '+str(自身.退出码)


class 终端读取:
    '终端类调用与结果的读法。外壳与发送共用一份判断'

    @staticmethod
    def 计算块文案()->dict:
        '终端块要的全部文案。信号、退出码与命令行是函数，展开两项可给字符串'

        def 命令行(行号:object)->str:
            '命令第几行'
            return '命令第 '+str(行号)+' 行'

        def 信号(信号值:object)->str:
            '信号文字'
            return '信号 '+str(信号值)

        def 退出码(码:object)->str:
            '退出码文字'
            return '退出码 '+str(码)

        def 展开无障碍(隐藏行数:object)->str:
            '展开被折叠行的无障碍名'
            return '展开其余 '+str(隐藏行数)+' 行输出'

        def 展开其余(隐藏行数:object)->str:
            '展开其余行'
            return '… 其余 '+str(隐藏行数)+' 行'

        return {
            'commandLine':命令行,
            'signal':信号,
            'exitCode':退出码,
            'noExitCode':'未正常退出',
            'running':'运行中',
            'failed':'失败',
            'done':'已完成',
            'copy':'复制',
            'copied':'复制成功',
            'noOutput':'无输出',
            'collapseAria':'收起输出',
            'collapse':'收起',
            'expandAria':展开无障碍,
            'expand':展开其余,
        }

    ################################ 路径 ################################

    @staticmethod
    def 消去点点(体:str,有根:bool,分隔符:str='/')->str:
        '无前导或尾随分隔符'
        保留=[]
        for 段 in re.split(r'[/\\]',体):
            if 段=='' or 段=='.':
                continue
            if 段=='..':
                if len(保留)>0 and 保留[-1]!='..':
                    保留.pop()
                elif not 有根:
                    保留.append(段)
                continue
            保留.append(段)
        return 分隔符.join(保留)

    @classmethod
    def 归一化路径(类,路径:str)->str:
        '分隔符按原文保留。UNC 的服务器和共享不弹出'
        if 点点段.search(路径) is None:
            return 路径
        unc=unc形.match(路径)
        if unc is not None:
            根='\\\\'+unc.group(1)+'\\'+unc.group(2)
            其余=类.消去点点(路径[unc.end():],True)
            return 根 if 其余=='' else 根+'\\'+其余
        反斜='\\' in 路径 and '/' not in 路径
        分隔符='\\' if 反斜 else '/'
        有根=有根形.match(路径) is not None
        盘=盘符形.match(路径)
        盘符=盘.group(0) if 盘 is not None else ''
        体=类.消去点点(路径[len(盘符):],有根 or 盘符!='',分隔符)
        前导=分隔符 if 有根 else ''
        if 盘符=='':
            return 前导+体
        if 有根:
            return 盘符+前导+体
        return 盘符+分隔符+体

    @classmethod
    def 解析工作区(类,视图工作区:str|None,会话工作区:str|None)->str|None:
        '绝对原样，相对接到会话工作区，省略则用会话工作区'
        if 视图工作区 is None or 视图工作区=='':
            return 会话工作区
        if 会话工作区 is None or 会话工作区=='':
            return 类.归一化路径(视图工作区)
        return 类.归一化路径(工作区路径.工作区路径工具.解析工作区路径(会话工作区,视图工作区))

    ################################ 调用 ################################

    @staticmethod
    def 读外壳调用(名称:str,参数:dict)->终端调用|None:
        'bash 或 pwsh 的调用形状。缺描述视为持久外壳，参数畸形给 None'
        if 名称 not in 外壳调用名:
            return None
        命令=参数.get('command')
        if type(命令) is not str or 命令.strip()=='':
            return None
        #超时、工作目录、后台标记类型不对就整段丢掉
        if 'timeoutMs' in 参数:
            超时=参数['timeoutMs']
            if type(超时) is not int and type(超时) is not float:
                return None
            if 超时!=超时 or 超时<=0 or 超时==float('inf'):
                return None
        if 'workdir' in 参数 and type(参数['workdir']) is not str:
            return None
        if 'run_in_background' in 参数 and type(参数['run_in_background']) is not bool:
            return None
        if 'description' not in 参数:
            return 终端调用(
                种类=调用种类.外壳,
                命令=命令,
                说明=None,
                工作目录=None,
                会话标识=None,
                持久=True,
                后台=False,
            )
        描述=参数['description']
        if type(描述) is not str or 描述.strip()=='':
            return None
        工作目录=参数.get('workdir')
        return 终端调用(
            种类=调用种类.外壳,
            命令=命令,
            说明=描述,
            工作目录=工作目录 if type(工作目录) is str else None,
            会话标识=None,
            持久=False,
            后台=参数.get('run_in_background') is True,
        )

    @staticmethod
    def 读发送调用(名称:str,参数:dict)->终端调用|None:
        'terminal_send 的调用形状。空文本用一句中文占位，后台发送不进卡'
        if 名称!=发送调用名:
            return None
        会话标识=参数.get('sessionId')
        文本=参数.get('text')
        if type(会话标识) is not str or 会话标识=='':
            return None
        if type(文本) is not str:
            return None
        if 'submit' in 参数 and type(参数['submit']) is not bool:
            return None
        if 'run_in_background' in 参数 and type(参数['run_in_background']) is not bool:
            return None
        if 参数.get('run_in_background') is True:
            return None
        return 终端调用(
            种类=调用种类.发送,
            命令=文本 if 文本!='' else 发送空文本,
            说明=发送说明前缀+会话标识,
            工作目录=None,
            会话标识=会话标识,
            持久=False,
            后台=False,
        )

    @classmethod
    def 读调用(类,块:dict)->终端调用|None:
        '一次终端类调用的形状。外壳与发送都认，都不是就给 None'
        已解析=工具块读取.解析调用(块)
        if 已解析 is None:
            return None
        调用=类.读外壳调用(已解析.名称,已解析.参数)
        if 调用 is not None:
            return 调用
        return 类.读发送调用(已解析.名称,已解析.参数)

    @classmethod
    def 是溢出外壳调用(类,块:dict)->bool:
        '前台外壳结果末尾带溢出须知'
        if 'kind' not in 块:
            return False
        已解析=工具块读取.解析调用(块)
        if 已解析 is None:
            return False
        调用=类.读外壳调用(已解析.名称,已解析.参数)
        if 调用 is None or 调用.后台:
            return False
        输出=工具块读取.计算单结果文本(块)
        return 输出 is not None and 溢出策略.含溢出须知(输出)

    @staticmethod
    def 读退出状态(文本:str)->tuple:
        '拆掉末尾信号或退出码标记。没有标记则退出码 0'
        信号=信号标记.search(文本)
        if 信号 is not None:
            return 文本[:信号.start()],未传,信号.group(1)
        退出=退出标记.search(文本)
        if 退出 is not None:
            码=None if 退出.group(1)=='null' else int(退出.group(1))
            return 文本[:退出.start()],码,未传
        return 文本,0,未传

    @classmethod
    def 解析终端卡片(类,块:dict,会话工作区:str|None=None)->终端卡片|None:
        '''一次调用的终端卡。不是终端类调用、失败、持久或溢出时给 None。

        工作目录按 记录的绝对路径 → 解析后的请求 → 绝对请求 的顺序取；
        相对路径在运行中不显示，因为还没有结果能确认它落在哪。'''
        调用=类.读调用(块)
        if 调用 is None:
            return None
        已结算='kind' in 块
        绝对请求=None
        if type(调用.工作目录) is str and 工作区路径.工作区路径工具.是否绝对工作区路径(调用.工作目录):
            绝对请求=类.归一化路径(调用.工作目录)
        if 已结算:
            记录=工具块读取.计算已记录路径(块.get('meta'),'cwd')
            if 记录 is not None:
                展示=记录
            elif not 调用.是发送() and 块.get('parentCallId') is None:
                展示=类.解析工作区(调用.工作目录,会话工作区)
            else:
                展示=绝对请求
        else:
            展示=绝对请求
        if not 已结算:
            return 终端卡片(调用=调用,工作目录=展示,运行中=True,输出=None)
        #失败、持久、溢出不进卡；后台外壳没有输出可拆
        if 块.get('isError') or 调用.持久 or 类.是溢出外壳调用(块):
            return None
        if 调用.后台:
            return 终端卡片(调用=调用,工作目录=展示,运行中=False,输出=None)
        输出=工具块读取.计算单结果文本(块)
        if 输出 is None:
            return None
        #发送保留原文，外壳再拆末尾的退出标记
        if 调用.是发送():
            return 终端卡片(调用=调用,工作目录=展示,运行中=False,输出=输出)
        正文,退出码,信号=类.读退出状态(输出)
        return 终端卡片(
            调用=调用,
            工作目录=展示,
            运行中=False,
            输出=正文,
            退出码=退出码,
            信号=信号,
        )
