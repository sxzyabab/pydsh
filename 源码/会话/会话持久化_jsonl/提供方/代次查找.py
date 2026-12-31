'代次查找与头读取：在不读事件行的前提下选出权威代'
from __future__ import annotations
lazy import hashlib,json,os
lazy from ....基础设施.通用工具 import 紧凑json编码
lazy from ....内核.会话 import 会话格式版本
lazy from ...会话格式目录 import 会话格式目录
lazy from ...会话持久化 import 持久化错误, 会话格式不支持错误, 会话持久化损坏错误
lazy from ..格式.格式 import 产物路径工具, 物理头工具
lazy from ..格式.zstd编解码 import 帧工具
lazy from ..异常 import 会话文件错误
lazy from ..存储与代次.代次.身份 import 代次文件工具
lazy from .代次数据 import 代次文件, 代次选中, 代次头, 代次产物

__all__=['代次查找面']


class 代次查找面:
    '按会话目录选出权威代，并只读头'

    def 相反压缩(自身)->str:
        '返回与当前配置相反的压缩模式'
        return 'none' if 自身.压缩=='zstd' else 'zstd'

    def 查找日志(自身,标识:str,信号:object=None)->代次选中|None:
        '''在根下按会话目录选出权威不可变代。

        会话目录名就是编码后的 id，所以先按目录名过滤，只有名字对上才读文件头——
        不再为每个会话开一次文件
        '''
        if not os.path.isdir(自身.根):
            return None
        目标目录名=产物路径工具.编码路径分量(str(标识))
        for 项目名 in os.listdir(自身.根):
            项目路径=os.path.join(自身.根,项目名)
            if not os.path.isdir(项目路径):
                continue
            会话路径=os.path.join(项目路径,目标目录名)
            if not os.path.isdir(会话路径):
                continue
            选中=自身.解析目录内代(会话路径,信号)
            if 选中 is None:
                continue
            try:#目录名对上了，仍读一次头确认 id（防手工建目录）
                会话头行=自身.读取代次头(选中,None,信号)
            except (持久化错误,OSError,UnicodeDecodeError,ValueError):
                continue
            if 会话头行 is not None and 会话头行.会话头['id']==标识:
                return 选中
        return None

    def 解析目录内代(自身,目录:str,信号:object=None)->代次选中|None:
        '在一个会话目录内选出数值最高的规范代'
        try:
            名称列表=os.listdir(目录)
        except FileNotFoundError:
            return None
        代列表=[]
        相反=[]
        for 文件名 in 名称列表:
            版本=产物路径工具.解析代次日志文件名(文件名,自身.压缩)
            if 版本 is not None:
                代列表.append(代次文件(os.path.join(目录,文件名),版本))
                continue
            if 产物路径工具.解析代次日志文件名(文件名,自身.相反压缩()) is not None:
                相反.append(os.path.join(目录,文件名))
        if len(相反)>0:
            raise 持久化错误(
                f'会话目录里混用了两种压缩编码：{os.path.basename(相反[0])}')
        if len(代列表)==0:
            return None
        最新=代列表[0]#最高版本；同版本保留先出现的那份
        序号=1
        while 序号<len(代列表):
            if 代列表[序号].版本>最新.版本:
                最新=代列表[序号]
            序号+=1
        return 代次选中(
            最新.路径,
            最新.版本,
            os.path.join(目录,产物路径工具.代次日志文件名(会话格式目录.当前版本,自身.压缩)),
        )

    def 读取明文首行(自身,路径:str,信号:object=None)->str|None:
        '按块读第一条以换行终止的行'
        with open(路径,'rb') as 文件:
            块列表=[]
            while True:
                块=文件.read(8192)
                if not 块:
                    return None
                换行=块.find(b'\n')
                if 换行>=0:
                    块列表.append(块[:换行])
                    return b''.join(块列表).decode('utf-8')
                块列表.append(块)

    def 读取首帧zstd行(自身,路径:str,信号:object=None)->str|None:
        '只读并校验可独立压缩的头帧'
        with open(路径,'rb') as 文件:
            内容=b''
            while True:
                块=文件.read(8192)
                if not 块:
                    return None
                内容+=块
                try:#帧结构或头校验失败都算这份日志损坏
                    帧列表=帧工具.扫描帧(内容,1).帧列表
                    if len(帧列表)==0:
                        continue
                    首=帧列表[0]
                    明文=帧工具.解压帧(内容[首.起点:首.终点])
                    物理头工具.断言首帧(明文)
                except 会话文件错误 as 错误:
                    raise 会话持久化损坏错误(
                        f'Zstandard 会话日志损坏：头帧校验失败: {错误}',错误) from 错误
                return 明文[:-1].decode('utf-8')

    def 读取代次头(自身,选中:代次选中,期望标识:str|None=None,信号:object=None)->代次头|None:
        '读并翻译一代头，不看事件行'
        try:
            if 自身.压缩=='zstd':
                文本=自身.读取首帧zstd行(选中.源路径,信号)
            else:
                文本=自身.读取明文首行(选中.源路径,信号)
        except FileNotFoundError:
            return None
        if 文本 is None:
            return None
        try:
            值=json.loads(文本)
        except (ValueError,TypeError):
            return None
        物理头工具.断言无已退役字段(值)
        结果=会话格式目录.读取头(值)#读取头仍按读头线格式交回字典，本包按 status 分支
        if 'storedVersion' in 结果 and 结果['storedVersion'] is not None and 结果['storedVersion']!=选中.源版本:
            raise 持久化错误(
                f'会话代文件名标的是 v{选中.源版本}，但它的头标的是 v{结果["storedVersion"]}')
        #不支持的代次大声拒绝，畸形头当作没有这份代
        if 结果['status']=='unsupported':
            物理标识=''
            if isinstance(值,dict) and 'id' in 值:
                物理标识=str(值['id'])
            原因=结果['reason']
            if 结果.get('storedVersion') is not None and 结果['storedVersion']>会话格式版本:
                原因=f'会话 {物理标识!r} 的存盘格式是 v{结果["storedVersion"]}，本构建只支持 v{会话格式版本}'
            raise 会话格式不支持错误(原因,{'kind':'jsonl','path':选中.源路径})
        if 结果['status']=='malformed':
            return None
        会话头=自身.当代头(结果['header'])
        if 期望标识 is not None and 会话头['id']!=期望标识:
            raise 持久化错误('已存会话身份不符')
        return 代次头(会话头,结果['status'])

    def 当代头(自身,会话头:dict)->dict:
        '把目录字符串身份收成当代会话头'
        if 会话头['version']!=会话格式版本:
            raise 持久化错误(f'格式目录返回了非当代的逻辑头 v{会话头["version"]}')
        return 物理头工具.头行转元数据(会话头)

    def 列出代次(自身,信号:object=None)->list:
        '枚举选出的物理代，不解读头或体'
        源列表=[]
        if not os.path.isdir(自身.根):
            return 源列表
        for 项目名 in os.listdir(自身.根):
            项目路径=os.path.join(自身.根,项目名)
            if not os.path.isdir(项目路径):
                continue
            for 会话名 in os.listdir(项目路径):
                会话路径=os.path.join(项目路径,会话名)
                if not os.path.isdir(会话路径):
                    continue
                选中=自身.解析目录内代(会话路径,信号)
                if 选中 is not None:
                    源列表.append(选中)
        return 源列表

    def 历史语料修订(自身,信号:object=None)->str:
        '历史逻辑事件依赖整份语料，含头不可读成员'
        路径列表=sorted(代源.源路径 for 代源 in 自身.列出代次(信号))
        摘要=hashlib.sha256()
        for 路径 in 路径列表:
            try:
                修订=代次文件工具.从状态(os.stat(路径)).成串()
            except FileNotFoundError:
                修订='missing'
            摘要.update(紧凑json编码([路径,修订]).encode('utf-8'))
        return 摘要.hexdigest()

    def 列出产物(自身,信号:object=None)->list:
        '扫描根下全部规范代产物'
        结果=[]
        见过产物标识=set()
        for 选中 in 自身.列出代次(信号):
            try:
                会话头行=自身.读取代次头(选中,None,信号)
            except (会话格式不支持错误,会话持久化损坏错误):
                continue
            if 会话头行 is None:
                continue
            会话头=会话头行.会话头
            if 会话头['id'] in 见过产物标识:
                raise 持久化错误(f'JSONL 会话 id {会话头["id"]!r} 在多个项目目录里重复出现')
            见过产物标识.add(会话头['id'])
            结果.append(代次产物(会话头,会话头行.格式状态,选中.源路径,选中.源版本))
        return 结果
