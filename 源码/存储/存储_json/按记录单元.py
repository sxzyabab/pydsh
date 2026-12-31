'per-record 布局：单元是目录，每条记录一个文档。目录是权威，本对象不留记录缓存'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy import json,os,re,time
lazy from ..存储 import 介质格式错误,状态未知错误
lazy from ..存储 import 键值单元
lazy from .格式 import 单元状态,按记录文档工具,解析记录
lazy from ...工具.原子写入 import 原子发布工具,耐久档_同步目录
if 仅类型检查:
    from ..存储 import 键值单元描述符,单元快照
__all__=['按记录Json单元']

#键会变成路径段，这个集合在各系统上都安全
安全键正则=re.compile(r'^[a-zA-Z0-9_-]+\Z',re.ASCII)

class 按记录读写工具:
    '按记录布局下校验路径键，并读一条带版本戳的文档'

    @staticmethod
    def 断言安全键(单元名:str,键:str):
        '不安全的键在任何删除或写入之前拒绝'
        if 安全键正则.fullmatch(键) is None:
            raise 介质格式错误(
                f"单元 '{单元名}' 的按记录键 '{键}' 不能作为路径段",
            )

    @staticmethod
    def 读取记录(路径:str,版本表:tuple)->tuple:
        '读一条文档。读不到或不是本单元接受的版本时，第一项为 False'
        try:
            with open(路径,'r',encoding='utf-8') as 文件:
                文本=文件.read()
        except OSError:
            return False,None
        return 解析记录(文本,版本表)


def _加载表记录(记录映射:dict,版本表:tuple,目录:str):
    '把一张表目录里能认的文档放进记录映射。坏文件和过期版本当作没有这条记录'
    try:
        扫描=os.scandir(目录)
    except FileNotFoundError:
        return
    with 扫描:
        for 项 in 扫描:
            名=项.name
            if not 名.endswith('.json'):
                continue
            键=名[:-5]
            if 安全键正则.fullmatch(键) is None:
                continue
            有效,值=按记录读写工具.读取记录(项.path,版本表)
            if 有效:
                记录映射[键]=值

def _引导遗留单元(描述符:键值单元描述符,目录:str,状态:单元状态):
    '新目录还没有任何声明过的内容时，从旁边的整文件把接受版本的记录拆成按记录文档。旧文件保留不动'
    #旧整文件读不到、头不对或版本不接受，就当没有遗留
    遗留路径=os.path.join(os.path.dirname(目录),描述符.名称+'.json')
    try:
        with open(遗留路径,'r',encoding='utf-8') as 文件:
            文本=文件.read()
    except FileNotFoundError:
        return
    try:
        文档=json.loads(文本)
    except json.JSONDecodeError:
        return
    if not isinstance(文档,dict):
        return
    单元头=文档['unit'] if 'unit' in 文档 else None
    if not isinstance(单元头,dict) or 'name' not in 单元头 or 单元头['name']!=描述符.名称:
        return
    版本=单元头['version'] if 'version' in 单元头 else None
    if isinstance(版本,bool) or not isinstance(版本,int) or 版本 not in 描述符.接受版本():
        return
    表映射=文档['tables'] if 'tables' in 文档 else None
    if not isinstance(表映射,dict):
        return
    for 表名,记录 in 表映射.items():
        if 表名 not in 状态.记录映射 or not isinstance(记录,dict):
            continue
        目标=状态.记录映射[表名]
        for 键,值 in 记录.items():
            if 安全键正则.fullmatch(键) is None:
                continue
            路径=os.path.join(目录,表名,键+'.json')
            原子写(路径,按记录文档工具.序列化记录(描述符.版本,值))
            目标[键]=值

def _加载按记录状态(描述符:键值单元描述符,目录:str)->单元状态:
    '从目录重建状态。声明过的表目录或 global.json 一旦存在，就不再从遗留整文件引导'
    版本表=描述符.接受版本()
    状态=单元状态(描述符.版本,None,{表:{} for 表 in 描述符.表名})
    有新树=False
    try:
        扫描=os.scandir(目录)
    except FileNotFoundError:
        扫描=None
    if 扫描 is not None:
        with 扫描:
            for 项 in 扫描:
                if 项.is_dir(follow_symlinks=False) and 项.name in 状态.记录映射:
                    _加载表记录(状态.记录映射[项.name],版本表,项.path)
                    有新树=True
                elif 项.name=='global.json' and 描述符.有全局:
                    有效,值=按记录读写工具.读取记录(项.path,版本表)
                    if 有效:
                        状态.全局值=值
                    有新树=True
    if not 有新树:
        _引导遗留单元(描述符,目录,状态)
    return 状态

class 按记录Json单元(键值单元):
    '按记录目录。批量删除先改名移出可读集，恢复失败则单元进入状态未知错误'
    可备份记录=True
    def __init__(自身,描述符:键值单元描述符,目录:str,关闭回调:可调用):
        super().__init__(描述符,关闭回调)
        自身._目录=目录

    def 全部读出(自身)->单元快照:
        '重新读目录'
        自身._断言打开()
        return _加载按记录状态(自身.描述符,自身._目录).快照()

    def 写记录(自身,表:str,键:str,值:object):
        '原子替换这一条记录自己的文档'
        自身._断言打开()
        按记录读写工具.断言安全键(自身.描述符.名称,键)
        路径=os.path.join(自身._表目录(表),键+'.json')
        原子发布工具.发布(路径,按记录文档工具.序列化记录(自身.描述符.版本,值),耐久档_同步目录)

    def 删记录(自身,表:str,键列表:list):
        '一批记录先改名为 .deleting，目录同步成功后再删掉暂存文件。空批次不碰介质'
        自身._断言打开()
        唯一=list(dict.fromkeys(键列表))
        for 键 in 唯一:
            按记录读写工具.断言安全键(自身.描述符.名称,键)
        自身._删除一批(自身._表目录(表),唯一)

    def 备份记录(自身,表:str,键:str)->str:
        '把文档改名为不再以 .json 结尾的备份，之后的读取会把它当缺席。返回备份路径'
        自身._断言打开()
        按记录读写工具.断言安全键(自身.描述符.名称,键)
        路径=os.path.join(自身._表目录(表),键+'.json')
        本地=time.localtime()#同一分钟再次备份会覆盖上一份
        移到=路径+f'.bak.{本地.tm_year:04d}{本地.tm_mon:02d}{本地.tm_mday:02d}{本地.tm_hour:02d}{本地.tm_min:02d}'
        os.replace(路径,移到)
        return 移到

    def 写全局(自身,值:object):
        '替换全局文档。未声明全局槽时拒绝'
        自身._断言打开()
        if not 自身.描述符.有全局:
            raise 介质格式错误(f"单元 '{自身.描述符.名称}' 未声明全局槽")
        原子发布工具.发布(os.path.join(自身._目录,'global.json'),按记录文档工具.序列化记录(自身.描述符.版本,值),耐久档_同步目录)

    def _表目录(自身,表:str)->str:
        if 表 not in 自身.描述符.表名:
            raise 介质格式错误(f"单元 '{自身.描述符.名称}' 未声明表 '{表}'")
        return os.path.join(自身._目录,表)

    def _删除一批(自身,目录:str,键列表:list):
        '暂存失败且无法改回原名时，把单元标成状态未知错误并抛出'
        暂存名单=[]
        #先改名为 .deleting；目录同步成功后才离开可读集
        try:
            for 键 in 键列表:
                源=os.path.join(目录,键+'.json')
                目标=源+'.deleting'
                try:
                    os.replace(源,目标)
                except FileNotFoundError:
                    continue
                暂存名单.append((源,目标))
            if len(暂存名单)>0:
                原子发布工具.同步目录(目录)
        except Exception as 错误:
            恢复失败=[]
            for 源,目标 in 暂存名单:
                try:
                    os.replace(目标,源)
                except Exception as 恢复错误:
                    恢复失败.append(恢复错误)
            if len(暂存名单)>0:
                try:
                    原子发布工具.同步目录(目录)
                except Exception as 恢复错误:
                    恢复失败.append(恢复错误)
            if len(恢复失败)==0:
                raise
            自身._不可用=状态未知错误(
                f"单元 '{自身.描述符.名称}' 批量删除失败后无法恢复，可读状态未知（恢复失败 {len(恢复失败)} 次）",
                原因=错误,
            )
            raise 自身._不可用
        for 源,目标 in 暂存名单:
            try:
                os.remove(目标)
            except OSError:
                pass#残留文件不以 .json 结尾，之后的读取不会把它当记录
