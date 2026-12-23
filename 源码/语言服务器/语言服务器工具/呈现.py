'`lsp` 工具的纯格式化与坐标转换'
from __future__ import annotations
import ntpath
import posixpath
import re
from urllib.parse import unquote,urlparse
from ...内核.工具 import 工具参数错误
from dataclasses import dataclass as 数据类
from ..语言服务器 import 语言服务器操作,语言服务器位置

默认最大位置数=100
默认最大结果字符数=16000

__all__=[
    '语言服务器操作列表','默认最大位置数','默认最大结果字符数','工具查询输入',
    '解析语言服务器参数','格式化位置列表','格式化悬停','呈现语言服务器调用','渲染uri',
]

语言服务器操作列表=list(语言服务器操作)
盘符路径=re.compile(r'^/[a-z](?::|%3A)',re.IGNORECASE)#file URI 路径里的视窗盘符


@数据类(frozen=True)
class 工具查询输入:
    '工具参数校验后的查询输入。工作区根由执行时补上'
    操作:str
    文件路径:str
    位置:语言服务器位置

def 校验一基坐标(坐标值:object,名称:str)->int:
    '模型坐标从 1 开始。排除布尔'
    if isinstance(坐标值,bool) or isinstance(坐标值,int) is False or 坐标值<1:
        raise 工具参数错误([名称+' 必须是正整数（从 1 起算）'])
    return 坐标值

def 解析语言服务器参数(参数:dict)->工具查询输入:
    'operation 必须是四种之一；line/character 为正整数。参数是工具入参 dict'
    if 'operation' not in 参数:
        raise 工具参数错误(['operation 必须是 '+', '.join(语言服务器操作列表)+' 之一'])
    操作=参数['operation']
    if 操作 not in 语言服务器操作:
        raise 工具参数错误(['operation 必须是 '+', '.join(语言服务器操作列表)+' 之一'])
    if 'file_path' not in 参数:
        raise 工具参数错误(['file_path 必须是非空字符串'])
    路径=str(参数['file_path']).strip()
    if 路径=='':
        raise 工具参数错误(['file_path 必须是非空字符串'])
    行=校验一基坐标(参数['line'] if 'line' in 参数 else None,'line')
    列=校验一基坐标(参数['character'] if 'character' in 参数 else None,'character')
    return 工具查询输入(操作,路径,语言服务器位置(行-1,列-1))#一基改成缝的零基

def 限制结果(文本:str,最大字符:int,种类:str)->str:
    '完整结果含截断说明本身，按字符计'
    if len(文本)<=最大字符:
        return 文本
    标记='\n… '+种类+' truncated (limit '+str(最大字符)+' characters).'
    if len(标记)>=最大字符:#说明本身就超过上限
        return 标记[:最大字符]
    return 文本[:最大字符-len(标记)]+标记

def 含编码分隔(路径名:str,含反斜杠:bool)->bool:
    '编码后的路径分隔符按文件 URL 规则拒绝'
    小写=路径名.lower()
    位置=0
    while 位置<len(小写):
        位置=小写.find('%',位置)
        if 位置<0 or 位置+2>=len(小写):
            return False
        片段=小写[位置:位置+3]
        if 片段=='%2f' or (含反斜杠 and 片段=='%5c'):#%2f / %5c 是编码后的分隔符
            return True
        位置+=1
    return False

def 解码国际域名(主机名:str)->str:
    '把 punycode 主机名转回 Unicode'
    try:
        return 主机名.encode('ascii').decode('idna')
    except Exception:#不是 punycode 就保持原文
        return 主机名

def 解析视窗文件路径(地址:object)->str:
    '视窗世界的 file URL 转绝对路径'
    路径名=地址.path or ''
    if 含编码分隔(路径名,True):
        raise ValueError('encoded separator')
    解码=unquote(路径名)
    主机=地址.hostname or ''
    if 主机!='':#带主机是 UNC
        return '\\\\'+解码国际域名(主机)+解码.replace('/','\\')
    if len(解码)<3 or 解码[2]!=':' or not 解码[1].isalpha():
        raise ValueError('not absolute')
    return 解码[1:].replace('/','\\')#file URL 的路径带前导斜杠

def 解析正斜杠文件路径(地址:object)->str:
    'POSIX 世界的 file URL 转绝对路径'
    if (地址.hostname or '')!='':
        raise ValueError('host')
    路径名=地址.path or ''
    if 含编码分隔(路径名,False):
        raise ValueError('encoded separator')
    return unquote(路径名)

def 解析文件路径(地址:object,视窗:bool)->str|None:
    '按执行世界解码 file URL，畸形则没有路径'
    try:
        路径=解析视窗文件路径(地址) if 视窗 else 解析正斜杠文件路径(地址)
    except Exception:#畸形转义或权限段
        return None
    if '\0' in 路径:
        return None
    return 路径

def 解析网址(文本:str)->object:
    '非法 URL 没有地址'
    try:
        地址=urlparse(文本)
    except ValueError:
        return None
    if 地址.scheme=='':#相对引用没有地址
        return None
    return 地址

def 计算相对路径(基:str,目标:str,视窗:bool)->str:
    '同一位置为空串；不同盘返回目标绝对路径'
    if 视窗:
        基规范=ntpath.normpath(基)
        目规范=ntpath.normpath(目标)
        基盘,基余=ntpath.splitdrive(基规范)
        目盘,目余=ntpath.splitdrive(目规范)
        if 基盘.lower()!=目盘.lower():#不同盘没有相对路径
            return 目规范
        基段=[路径段 for 路径段 in 基余.split('\\') if 路径段!='']
        目段=[路径段 for 路径段 in 目余.split('\\') if 路径段!='']
        公共=0
        while 公共<len(基段) and 公共<len(目段) and 基段[公共].lower()==目段[公共].lower():#盘内比较忽略大小写
            公共+=1
        下段=['..']*(len(基段)-公共)+目段[公共:]
        if len(下段)==0:
            return ''
        return '\\'.join(下段)
    规范基=posixpath.normpath(基)
    规范目=posixpath.normpath(目标)
    if 规范基==规范目:
        return ''
    return posixpath.relpath(规范目,规范基)

def 渲染uri(uri:object,工作区uri:object)->str:
    '工作区内的 file URI 变成相对路径，其余保留 URI 或绝对路径'
    文本=str(uri)
    if 文本.startswith('file:') is False:
        return 文本
    目标=解析网址(文本)
    工作区=解析网址(str(工作区uri))
    if 目标 is None or 工作区 is None:
        return 文本
    if 工作区.scheme!='file':
        return 文本
    工作区路径名=工作区.path or ''
    目标路径名=目标.path or ''
    #有主机或盘符路径就按视窗世界解析。两个世界不同时交绝对路径
    视窗世界=(工作区.hostname or '')!='' or 盘符路径.match(工作区路径名) is not None
    目标视窗=视窗世界 and ((目标.hostname or '')!='' or 盘符路径.match(目标路径名) is not None)
    工作区路径=解析文件路径(工作区,视窗世界)
    目标路径=解析文件路径(目标,目标视窗)
    if 工作区路径 is None or 目标路径 is None:
        return 文本
    if 视窗世界!=目标视窗:
        return 目标路径
    分隔='\\' if 视窗世界 else '/'
    相对=计算相对路径(工作区路径,目标路径,视窗世界)
    绝对=ntpath.isabs(相对) if 视窗世界 else posixpath.isabs(相对)
    在外=相对=='..' or 相对.startswith('..'+分隔) or 绝对
    if 相对=='':#同一位置显示成当前目录
        渲染='.'
    elif 在外:
        渲染=目标路径
    else:
        渲染=相对
    if 视窗世界:#模型看见的是正斜杠
        return 渲染.replace('\\','/')
    return 渲染

def 格式化位置列表(位置列表:list,工作区uri:object,最大位置数:int,最大结果字符数:int)->str:
    '按文件分组并转回一基 path:line:character。位置是工具输出字典'
    if len(位置列表)==0:
        return 限制结果('No results.',最大结果字符数,'locations')
    展示=位置列表[:最大位置数]
    省略=len(位置列表)-len(展示)
    分组={}
    for 位置 in 展示:
        路径=渲染uri(位置['uri'],工作区uri)
        起点=位置['range']['start']
        if 路径 not in 分组:
            分组[路径]=[]
        分组[路径].append(路径+':'+str(起点['line']+1)+':'+str(起点['character']+1))#零基改回一基
    输出行列表=[]
    for 条目 in 分组.values():#按首次出现的文件
        输出行列表.extend(条目)
    if 省略>0:
        输出行列表.append('… '+str(省略)+' more location'+('' if 省略==1 else 's')+' omitted (limit '+str(最大位置数)+').')
    return 限制结果('\n'.join(输出行列表),最大结果字符数,'locations')

def 格式化悬停(悬停:object,最大结果字符数:int)->str:
    'null 悬停给出固定文案。悬停是 dict'
    文本='没有悬停信息。' if 悬停 is None else str(悬停['contents'])
    return 限制结果(文本,最大结果字符数,'hover')

def 呈现语言服务器调用(参数:dict)->dict:
    '只依赖原始参数，不校验、不触 I/O。参数是工具入参 dict'
    return {
        'card':'generic',
        'kind':'search',
        'title':'LSP '+str(参数['operation'])+' '+str(参数['file_path'])+':'+str(参数['line'])+':'+str(参数['character']),
        'locations':[{'path':参数['file_path'],'line':参数['line']}],
    }
