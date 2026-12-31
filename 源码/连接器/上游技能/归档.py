'从 GitHub 提交归档下载并校验上游技能文件'
from __future__ import annotations
lazy import hashlib,io,os,tarfile,urllib.request
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查

__all__=['下载技能集','写入文件']
if 仅类型检查:
    from . import 上游技能集

文件类型={'0','1','2'}#tar typeflag 0/1/2

def 下载技能集(集合:上游技能集,地址表:object,超时毫秒:int,警告:可调用|None=None)->dict:
    """按前缀顺序下载 tar.gz，校验 sha256 与体积。
    集合含 owner、repository、commit、sha256、maxBytes、selection(directory/license/exclude)"""
    #repository 写成 owner/repo
    目录=集合.目录
    许可=集合.许可
    排除=set(集合.排除)
    期望=集合.摘要.lower()
    上限=集合.字节数
    路径='/'.join([集合.仓库,'tar.gz',集合.提交])
    末错=None
    #任一前缀下载、摘要、拆包成功即返回
    for 前缀 in 地址表:
        网址=前缀.rstrip('/')+'/'+路径
        try:
            with urllib.request.urlopen(网址,timeout=max(超时毫秒/1000.0,1.0)) as 响应:
                数据=响应.read()
        except Exception as 错误:
            末错=错误
            if 警告 is not None:
                警告('download failed from '+网址,错误)
            continue
        摘要=hashlib.sha256(数据).hexdigest()
        if 摘要!=期望:
            末错=RuntimeError('digest mismatch')
            if 警告 is not None:
                警告('sha256 mismatch for '+网址,末错)
            continue
        try:
            return 读归档(数据,目录,许可,排除,上限)
        except Exception as 错误:
            末错=错误
            if 警告 is not None:
                警告('archive parse failed',错误)
            continue
    raise RuntimeError('upstream-skills：无法下载技能集') from 末错

def 读归档(数据:bytes,目录:str,许可:str,排除:object,上限:int)->dict:
    '解开 gzip tar，留下 selection 指定的文件'
    #拒绝逃出顶层的路径，只收许可文件和目录内普通文件
    文件={}
    用量=0
    with tarfile.open(fileobj=io.BytesIO(数据),mode='r:gz') as 包:
        根=None
        for 成员 in 包:
            段=成员.name.replace('\\','/').rstrip('/').split('/')
            if any(s in ('','.','..') or '\\' in s for s in 段):
                raise RuntimeError('归档含有不安全路径 '+成员.name)
            if 根 is None:
                根=段[0]
            elif 段[0]!=根:
                raise RuntimeError('the archive holds '+成员.name+' outside its top-level directory')
            相对='/'.join(段[1:])
            if 相对=='' or 成员.isdir():
                continue
            保留=相对==许可 or (相对.startswith(目录+'/') and 相对 not in 排除)
            if not 保留:
                continue
            if not 成员.isfile():
                raise RuntimeError('the archive holds '+相对+' as a non-file')
            if 相对 in 文件:
                raise RuntimeError('the archive holds '+相对+' twice')
            用量+=成员.size
            if 用量>上限:
                raise RuntimeError('归档中保留的文件超过 '+str(上限)+' 字节')
            取出=包.extractfile(成员)
            if 取出 is None:
                raise RuntimeError('the archive holds '+相对+' without content')
            文件[相对]=取出.read()
    #许可文件不在留下来的集合里则失败
    if 许可 not in 文件:
        raise RuntimeError('归档缺少许可证文件 '+许可)
    return 文件

def 写入文件(文件表:dict,目标目录:str):
    '把路径→字节写进目标目录'
    for 路径,内容 in 文件表.items():
        完整=os.path.join(目标目录,*路径.split('/'))
        os.makedirs(os.path.dirname(完整),exist_ok=True)
        with open(完整,'wb') as 输出:
            输出.write(内容)
