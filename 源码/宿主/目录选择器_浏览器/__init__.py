'目录选择缝的浏览后端：一层目录列表和创建子目录，不在宿主屏幕上画任何东西'
from __future__ import annotations
lazy import os,sys,re,stat
lazy from bisect import insort as 有序插入
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ..目录选择器 import 目录选择器,目录项,目录列表
lazy from ..目录选择器 import 目录不可读,目录已存在,目录创建失败
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['浏览目录选择器','浏览配置']


class 浏览配置(BaseModel):
    '一层完整列表最多放上线路的子目录行数。未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    最大条目数:int=Field(1000,alias='maxEntries',ge=1,description='一层目录最多列出几个可进入子项')

def 候选取名(候选:扫描候选)->str:
    '有界窗口按目录名排序'
    return 候选.名称

class 路径工具:
    '判断路径是否完全限定'
    @staticmethod
    def 完全限定(路径:str,平台:str|None=None)->bool:
        'Windows 只认盘符绝对或完整 UNC。其余平台只认 POSIX 绝对。无盘符有根和不完整 UNC 不算'
        if 平台 is None:
            平台=sys.platform
        if 平台!='win32':
            return 路径.startswith('/')
        if 路径=='':
            return False
        首=路径[0]
        是根斜杠=首=='/' or 首=='\\'
        是盘符=('A'<=首<='Z' or 'a'<=首<='z') and len(路径)>2 and (路径[2]=='/' or 路径[2]=='\\')
        if not (是根斜杠 or 是盘符):
            return False
        return re.match(r'^(?:[A-Za-z]:[\\/]|[\\/]{2}[^\\/]+[\\/]+[^\\/]+)',路径) is not None

class 失败工具:
    '把列出或创建失败收成给人看的说明'
    @staticmethod
    def 失败说明(错误:object)->str:
        '给人看的失败原因。系统错误用 strerror，避免把路径写进说明'
        if isinstance(错误,OSError) and isinstance(错误.strerror,str) and 错误.strerror!='':
            return 错误.strerror
        return type(错误).__name__

@数据类(frozen=True)
class 扫描候选:
    '一层扫描里尚未判定能否进入的一项'
    名称:str
    是目录:bool
    是符号链接:bool

class 浏览能力:
    '这一服务存活期间的稳定 browse 能力'
    def __init__(自身,服务:浏览目录选择器):
        '记下所属浏览实现。种类供消费方分支'
        自身.服务=服务
        自身.种类='browse'

    def 列出(自身,路径:str|None=None,信号:object=None)->目录列表:
        '同步读一层。只保留按名排序的前 maxEntries 个可进入子目录，多留一格证明截断'
        家=os.path.expanduser('~')
        if 路径 is not None and not 路径工具.完全限定(路径):
            raise 目录不可读(路径,'不能列出：不是完全限定路径')
        if 路径 is None:
            待解析=家
        else:
            待解析=路径
        目标=os.path.abspath(待解析)
        保留=自身.服务.配置.最大条目数+1
        窗口=[]
        已驱逐=False
        try:
            with os.scandir(目标) as 层:
                while True:
                    try:
                        扫描项=next(层)
                    except StopIteration:
                        break
                    是目录=扫描项.is_dir(follow_symlinks=False)
                    是链接=扫描项.is_symlink()
                    if (not 是目录) and (not 是链接):
                        continue
                    候选=扫描候选(扫描项.name,是目录,是链接)
                    if len(窗口)==保留 and 候选.名称>=窗口[-1].名称:
                        已驱逐=True
                    else:
                        有序插入(窗口,候选,key=候选取名)
                        if len(窗口)>保留:
                            窗口.pop()
                            已驱逐=True
        except Exception as 错误:
            raise 目录不可读(目标,f'不能列出这一层目录：{失败工具.失败说明(错误)}')
        条目=[]
        截断=已驱逐
        for 候选 in 窗口:
            条目名=候选.名称
            子路径=os.path.join(目标,条目名)
            可进入=候选.是目录
            if (not 可进入) and 候选.是符号链接:
                try:
                    状态=os.stat(子路径)
                    可进入=stat.S_ISDIR(状态.st_mode)
                except OSError:
                    可进入=False
            if not 可进入:
                continue
            if len(条目)==自身.服务.配置.最大条目数:
                截断=True
                break
            条目.append(目录项(条目名,子路径,条目名.startswith('.')))
        屑=[]
        当前=目标
        while True:
            父=os.path.dirname(当前)
            if 父==当前:
                屑名=当前
            else:
                屑名=os.path.basename(当前)
            屑.append(目录项(屑名,当前,False))
            if 父==当前:
                break
            当前=父
        屑.reverse()
        return 目录列表(目标,家,tuple(屑),tuple(条目),截断)

    def 创建目录(自身,路径:str,名称:str)->str:
        '父目录必须完全限定，名字必须是单个路径段。不递归创建'
        if not 路径工具.完全限定(路径):
            raise 目录创建失败(路径,'不能创建：父路径不是完全限定路径')
        父=os.path.abspath(路径)
        空白=名称.strip()==''
        是点=名称=='.' or 名称=='..'
        有分隔=re.search(r'[/\\]',名称) is not None
        if 空白 or 是点 or 有分隔:
            if 空白:
                失败路径=os.path.join(父,名称)
            else:
                失败路径=os.path.normpath(os.path.join(父,名称))
            raise 目录创建失败(失败路径,f'“{名称}”不是单个路径段')
        目标=os.path.join(父,名称)
        try:
            os.mkdir(目标)
            return 目标
        except FileExistsError:
            raise 目录已存在(目标,'目录已存在')
        except OSError as 错误:
            raise 目录创建失败(目标,f'不能创建目录：{失败工具.失败说明(错误)}')

class 浏览目录选择器(目录选择器):
    'maxEntries 限制单次列出放上线路的子目录行数，默认 1000'
    Config=浏览配置

    def __init__(自身,上下文:上下文,配置值:浏览配置):
        '登记 directoryPicker，并留下稳定的 browse 能力对象'
        super().__init__(上下文)
        自身.配置=配置值
        自身.浏览能力=浏览能力(自身)

    def 能力(自身)->浏览能力:
        '返回稳定的 browse 能力对象'
        return 自身.浏览能力

default=浏览目录选择器
