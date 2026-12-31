'仓库文件：能匿名读的走单文件接口，其余走部分克隆'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import threading
lazy from urllib.parse import quote,urlparse
lazy from ....工具.插件详情 import (
    详情网络,
    npm文件工具,
    详情请求工具,
    自述文件名表,
    详情路径工具,
    详情文件 as 文件来源,#与 npm 来源同一载体
)
if 仅类型检查:
    from .仓库地址 import 仓库记录,仓库读取选项

__all__=['期约结果工具','仓库文件工具']

class 期约结果工具:
    '带 然后 的期约结算'
    @staticmethod
    def 等到结果(结果:object)->object:
        '依赖若返回带 然后 的期约则阻塞到结算；普通值原样返回'
        然后=getattr(结果,'然后',None)
        if not callable(然后):
            return 结果
        完成=threading.Event()
        盒子={}

        def 成功(结果值:object=None):
            '兑现'
            盒子['值']=结果值
            完成.set()

        def 失败(错误:object=None):
            '拒绝'
            if isinstance(错误,BaseException):
                盒子['错误']=错误
            elif 错误 is None:
                盒子['错误']=RuntimeError('rejected')#没有原因时仍要可抛
            else:
                盒子['错误']=RuntimeError(str(错误))
            完成.set()

        然后(成功,失败)
        完成.wait()
        if '错误' in 盒子:
            raise 盒子['错误']
        return 盒子.get('值')

class 仓库文件工具:
    '一份仓库在某提交上的文件入口'
    @staticmethod
    def 仓库文件(仓库:仓库记录,提交:str|None,选项:仓库读取选项)->object:
        '一份仓库在某提交上的文件。提交缺省为默认分支'
        if 仓库.主机=='github.com':
            接口='github'
        elif 仓库.主机 in 选项.GitLab主机列表:
            接口='gitlab'
        else:
            接口=None
        引用=提交 if 提交 is not None else 'HEAD'
        缓存=选项.缓存

        def 从接口(路径:str,最大字节:object,信号:object,经由:str)->object:
            '接口读到的字节。401、403、404 无法区分缺文件和私有仓库，返回 None'
            if 经由=='github':
                接口地址='https://raw.githubusercontent.com/'+仓库.项目+'/'+quote(引用,safe='')+'/'+npm文件工具.编码路径(路径)
            else:
                源=urlparse(仓库.网址).scheme+'://'+urlparse(仓库.网址).netloc#保留自建 GitLab 的方案和端口
                项目=quote(仓库.项目,safe='')
                文件=quote(路径,safe='')
                接口地址=源+'/api/v4/projects/'+项目+'/repository/files/'+文件+'/raw?ref='+quote(引用,safe='')
            正文=期约结果工具.等到结果(详情请求工具.请求正文(接口地址,最大字节,信号,{
                'timeoutMs':选项.超时毫秒,
                'lifetime':选项.寿命,
            }))
            if 正文.get('ok') is True:
                return 正文.get('bytes')
            状态=正文.get('status')
            if 状态!=404 and 状态!=401 and 状态!=403:
                raise 详情网络(f'{仓库.网址}: {路径} 返回 HTTP {状态}')
            return None

        def 读取(路径:str,最大字节:object,信号:object)->object:
            '读一个普通文件'
            if 接口 is not None:
                字节=从接口(路径,最大字节,信号,接口)
                if 字节 is not None or 期约结果工具.等到结果(缓存.是否公开(仓库.网址)):#公开仓库的缺失即不存在
                    return 字节
            return 期约结果工具.等到结果(缓存.读取(仓库.网址,提交,路径,最大字节))

        def 读自述(目录:str,最大字节:object,信号:object)->object:
            '读目录里的 README'
            if 接口 is not None:
                def 读一个(路径:str,上限:object,读信号:object)->object:
                    '接口读文件'
                    return 从接口(路径,上限,读信号,接口)
                找到=期约结果工具.等到结果(详情路径工具.按名读自述(读一个,目录,最大字节,信号,自述文件名表[:1]))#先问最常见的名字
                if 找到 is not None:
                    return 找到
                if 期约结果工具.等到结果(缓存.是否公开(仓库.网址)):#缺失可信才继续问其余名字
                    return 期约结果工具.等到结果(详情路径工具.按名读自述(读一个,目录,最大字节,信号,自述文件名表[1:]))
            return 期约结果工具.等到结果(缓存.读自述(仓库.网址,提交,目录,最大字节))

        return 文件来源('git:'+仓库.网址+'#'+引用,读取,读自述)
