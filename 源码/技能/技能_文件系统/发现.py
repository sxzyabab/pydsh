'从磁盘技能根读出技能。YAML 只活在 frontmatter 这一层'
from __future__ import annotations
import os,stat
import yaml
from dataclasses import dataclass as 数据类
from dataclasses import replace as 替换
from operator import attrgetter as 取属性
from typing import TYPE_CHECKING as 仅类型检查
from ...工具.主目录路径 import (
    规范化监视路径,
    解析主目录,
)
from ...文件系统.文件系统 import 不是文本
from ..技能 import 技能,技能调用策略,目录基址,是否技能名,捆绑技能排名
from .异常 import 技能文件系统错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...文件系统.文件系统 import 文件系统
    from ...内核.工具 import 工具执行

项目dsh排名=100
项目agents排名=200
自定义排名=300
用户dsh排名=400
用户agents排名=500
解析dsh家目录=解析主目录

@数据类
class 技能根:
    '一个待扫描的技能目录'
    路径:str
    来源:str
    排名:float
    项目根:str=None
    跳过系统:bool=False
    信任宿主:bool=False

@数据类
class 文件定位器:
    '技能文件和它的资源目录'
    路径:str
    目录:str

@数据类
class 技能文本:
    '读到的路径和正文'
    路径:str
    正文:str

@数据类
class 根条目:
    '根目录下的一条'
    条目名:str
    种类:str
    路径:str

def 错误消息(错误:object)->str:
    '任意失败写成一行'
    return str(错误)

def 是否缺失路径错误(错误:object)->bool:
    '路径不存在或不是目录'
    return isinstance(错误,FileNotFoundError)

def 是否缺失技能路径错误(错误:object)->bool:
    '技能路径缺失。路径不存在与不是目录都算，文件系统服务抛的也算'
    return isinstance(错误,FileNotFoundError)

def 校验正整数(字段:str,数值:object):
    '配置入口的正整数，布尔不算'
    if isinstance(数值,bool):
        raise TypeError('skill-filesystem: '+字段+' 必须是正整数')
    if isinstance(数值,float) and 数值.is_integer():
        数值=int(数值)
    if not isinstance(数值,int) or 数值<1:
        raise TypeError('skill-filesystem: '+字段+' 必须是正整数')

def 变更工具名(行动者:工具执行|None)->str|None:
    '只认 edit 和 write。行动者是工具执行对象，不是字典'
    if 行动者 is None:
        return None
    名称=getattr(行动者,'工具名',None)
    if 名称=='edit' or 名称=='write':
        return 名称
    return None

def 可选文件系统(上下文:上下文)->文件系统|None:
    '没有文件系统服务则 None'
    return 上下文.反射.获取服务('fs',False)

def 读取技能文本(上下文:上下文,路径:str,信任宿主:bool=False)->技能文本|None:
    '非信任根走文件系统服务，否则宿主直接读'
    文件系统服务=可选文件系统(上下文)
    if 文件系统服务 is not None and 信任宿主 is False:
        return 经文件系统读取技能文本(上下文,文件系统服务,路径)
    try:
        真实路径=os.path.realpath(路径)
        with open(真实路径,'r',encoding='utf-8') as 文件:
            return 技能文本(真实路径,文件.read())
    except (OSError,UnicodeDecodeError) as 错误:
        if 是否缺失技能路径错误(错误):
            return None
        raise 错误

def 经文件系统读取技能文本(上下文:上下文,文件系统服务:文件系统,路径:str)->技能文本|None:
    '经文件系统服务解析、看类型、读 UTF-8'
    try:
        目标=文件系统服务.解析(路径)
    except Exception as 错误:
        if 是否缺失技能路径错误(错误):
            return None
        raise 错误
    try:
        信息=文件系统服务.状态(目标)
    except Exception as 错误:
        if 是否缺失技能路径错误(错误):
            return None
        raise 错误
    if 信息 is None or 信息.类型!='file':
        return None
    try:
        return 技能文本(文件系统服务.进程路径(目标),文件系统服务.读取文本(目标))
    except Exception as 错误:
        if 是否缺失技能路径错误(错误):
            return None
        if not isinstance(错误,不是文本):
            raise 错误
        上下文.日志.警告('技能文件 '+路径+' 已忽略：读取文本文件失败，位置 '+str(目标.展示路径)+'：'+错误消息(错误))
        return None

def 找结束栏(原文:str,起点:int)->tuple|None:
    '结束 --- 的行起点和正文起点。没闭合则 None'
    行起点=起点
    while 行起点<=len(原文):
        下一换行=原文.find('\n',行起点)
        行结束=len(原文) if 下一换行<0 else 下一换行
        行=原文[行起点:行结束]
        if 行.endswith('\r'):
            行=行[:-1]
        if 行=='---':
            正文起点=len(原文) if 下一换行<0 else 下一换行+1
            return (行起点,正文起点)
        if 下一换行<0:
            return None
        行起点=下一换行+1
    return None

def 解析栏(原文:str)->tuple|None:
    '拆出 YAML 对象和正文。没有栏则 None'
    第一行结束=原文.find('\n')
    if 第一行结束<0:
        return None
    第一行=原文[0:第一行结束]
    if 第一行.endswith('\r'):
        第一行=第一行[:-1]
    if 第一行!='---':
        return None
    闭合=找结束栏(原文,第一行结束+1)
    if 闭合 is None:
        return None
    解析结果=yaml.safe_load(原文[第一行结束+1:闭合[0]])
    if not isinstance(解析结果,dict):
        return None
    return (解析结果,原文[闭合[1]:])

def 字符串字段(数据:dict,键:str)->str|None:
    'frontmatter 里的非空字符串。空串当没有'
    if 键 not in 数据:
        return None
    字段值=数据[键]
    if isinstance(字段值,str) and len(字段值)>0:
        return 字段值
    return None

def 拒绝旧调用键(数据:dict,旧键:str,规范键:str):
    '驼峰调用键不认'
    if 旧键 in 数据:
        raise 技能文件系统错误('frontmatter 字段 "'+旧键+'" 不受支持；请用 "'+规范键+'"')

def 栏布尔(数据:dict,键:str)->bool|None:
    '键不在则为 None。在但不是布尔则抛错'
    if 键 not in 数据:
        return None
    字段值=数据[键]
    if isinstance(字段值,bool):
        return 字段值
    if 字段值==1 or 字段值=='1':
        return True
    if 字段值==0 or 字段值=='0':
        return False
    if isinstance(字段值,str):
        规范=字段值.lower()
        if 规范=='true' or 规范=='yes' or 规范=='on':
            return True
        if 规范=='false' or 规范=='no' or 规范=='off':
            return False
    raise TypeError('frontmatter 字段 "'+键+'" 必须是布尔')

def 解析调用策略(数据:dict)->技能调用策略:
    'disable-model-invocation 与 user-invocable'
    拒绝旧调用键(数据,'disableModelInvocation','disable-model-invocation')
    拒绝旧调用键(数据,'modelInvocable','disable-model-invocation')
    拒绝旧调用键(数据,'userInvocable','user-invocable')
    禁用模型调用=栏布尔(数据,'disable-model-invocation')
    用户可调用=栏布尔(数据,'user-invocable')
    return 技能调用策略(禁用模型调用 is not True,用户可调用 is not False)

def 解析技能文件(路径:str,上下文:上下文,信任宿主:bool=False)->技能|None:
    '读并解析。缺失或非法则 None，调用方当作没有这份技能'
    #读不到文件就当没有这份技能
    原文=读取技能文本(上下文,路径,信任宿主)
    if 原文 is None:
        return None

    #栏拆不开或 YAML 非法时只记警告
    try:
        解析结果=解析栏(原文.正文)
    except yaml.YAMLError as 错误:
        上下文.日志.警告('技能文件 '+路径+' 已忽略：YAML frontmatter 非法：'+错误消息(错误))
        return None
    if 解析结果 is None:
        上下文.日志.警告('技能文件 '+路径+' 已忽略：缺少 YAML frontmatter')
        return None

    #名字、描述或调用策略不合法，同样只记警告
    数据,正文=解析结果
    名称=字符串字段(数据,'name')
    描述=字符串字段(数据,'description')
    if 名称 is None or 描述 is None:
        上下文.日志.警告('技能文件 '+路径+' 已忽略：frontmatter 必须有 name 和 description')
        return None
    if not 是否技能名(名称):
        上下文.日志.警告('技能文件 '+路径+' 已忽略：非法的技能名「'+名称+'」')
        return None
    try:
        调用=解析调用策略(数据)
    except (TypeError,技能文件系统错误) as 错误:
        上下文.日志.警告('技能文件 '+路径+' 已忽略：调用 frontmatter 非法：'+错误消息(错误))
        return None
    元数据=数据['metadata'] if 'metadata' in 数据 and isinstance(数据['metadata'],dict) else None
    return 技能(
        技能名=名称,
        描述=描述,
        调用=调用,
        路径=原文.路径,
        正文=正文.strip(),
        何时使用=字符串字段(数据,'whenToUse'),
        元数据=元数据,
    )

def 节点条目种类(完整路径:str,是目录:bool,是文件:bool,是符号链接:bool,上下文:上下文)->str|None:
    '跟随符号链接后是目录还是文件'
    if 是目录:
        return 'directory'
    if 是文件:
        return 'file'
    if 是符号链接 is False:
        return None
    try:
        信息=os.stat(完整路径)
        if stat.S_ISDIR(信息.st_mode):
            return 'directory'
        if stat.S_ISREG(信息.st_mode):
            return 'file'
        return None
    except OSError as 错误:
        上下文.日志.警告('技能条目 '+完整路径+' 已忽略：跟随符号链接失败：'+错误消息(错误))
        return None

def 经节点列技能根条目(技能根:技能根,上下文:上下文)->list:
    '宿主列目录'
    try:
        扫描=os.scandir(技能根.路径)
    except OSError as 错误:
        if 是否缺失技能路径错误(错误):
            return []
        raise 错误
    结果=[]
    for 条目 in 扫描:
        路径=os.path.join(技能根.路径,条目.name)
        种类=节点条目种类(路径,条目.is_dir(follow_symlinks=False),条目.is_file(follow_symlinks=False),条目.is_symlink(),上下文)
        结果.append(根条目(条目.name,种类 if 种类 is not None else 'other',路径))
    return 结果

def 经文件系统列技能根条目(技能根:技能根,文件系统服务:文件系统)->list:
    '文件系统服务列目录。服务返回的条目仍是它自己的记录'
    try:
        目标=文件系统服务.解析(技能根.路径)
        条目列表=文件系统服务.列目录(目标)
    except Exception as 错误:
        if 是否缺失技能路径错误(错误):
            return []
        raise 错误
    结果=[]
    for 条目 in 条目列表:
        结果.append(根条目(条目.名称,条目.类型,条目.目标.展示路径))
    return 结果

def 列技能根条目(技能根:技能根,上下文:上下文)->list:
    '非信任根走文件系统服务'
    文件系统服务=可选文件系统(上下文)
    if 文件系统服务 is not None and 技能根.信任宿主 is not True:
        return 经文件系统列技能根条目(技能根,文件系统服务)
    return 经节点列技能根条目(技能根,上下文)

def 发现根(技能根:技能根,上下文:上下文,提供方名:str)->list:
    '扫描一个根，返回候选技能'
    技能列表=[]
    条目列表=sorted(列技能根条目(技能根,上下文),key=取属性('条目名'))
    for 条目 in 条目列表:
        if 技能根.跳过系统 and 条目.条目名=='.system':
            continue
        if 条目.种类=='directory':
            定位器=文件定位器(os.path.join(条目.路径,'SKILL.md'),条目.路径)
        elif 条目.种类=='file' and 条目.条目名.endswith('.md'):
            定位器=文件定位器(条目.路径,技能根.路径)
        else:
            continue
        解析结果=解析技能文件(定位器.路径,上下文,技能根.信任宿主)
        if 解析结果 is None:
            continue
        技能列表.append(替换(
            解析结果,
            提供方名=提供方名,
            来源=技能根.来源,
            排名=技能根.排名,
            定位器=定位器,
            资源基址=目录基址(定位器.目录),
            正文=None,
        ))
    return 技能列表

def 经文件系统路径存在(路径:str,文件系统服务:文件系统)->bool:
    '文件系统服务看得到这条路径'
    try:
        目标=文件系统服务.解析(路径)
    except Exception:
        return False
    try:
        return 文件系统服务.状态(目标) is not None
    except Exception:
        return False

def 经节点路径存在(路径:str)->bool:
    '宿主看得到这条路径'
    try:
        os.stat(路径)
        return True
    except OSError:
        return False

def 路径存在(路径:str,文件系统服务:文件系统|None)->bool:
    '有服务走服务，否则走宿主'
    if 文件系统服务 is not None:
        return 经文件系统路径存在(路径,文件系统服务)
    return 经节点路径存在(路径)

def 查找项目根(工作目录:str,文件系统服务:文件系统|None)->str:
    '向上找含 .git 的目录。没有则退回工作目录'
    当前=工作目录
    while True:
        if 路径存在(os.path.join(当前,'.git'),文件系统服务):
            return 当前
        父路径=os.path.dirname(当前)
        if 父路径==当前:
            return 工作目录
        当前=父路径

__all__=[
    '项目dsh排名','项目agents排名','自定义排名','用户dsh排名','用户agents排名','捆绑技能排名',
    '解析dsh家目录','规范化监视路径','技能根','文件定位器','发现根','解析技能文件',
    '可选文件系统','查找项目根','校验正整数','变更工具名','错误消息','是否缺失路径错误',
]
