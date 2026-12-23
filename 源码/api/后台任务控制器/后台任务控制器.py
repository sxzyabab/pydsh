'宿主作业服务：把一个会话看得到的名册和一条作业的保留输出流给页面，并代人类停止作业。冲洗是把一阵提交收成一帧'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ...依赖.schemastery import 自然数字段
from ...依赖.cordis import 服务
from ...基础设施.通用工具 import utf8字节数
from ...基础设施.通用工具 import 是否整值数
from ...基础设施.通用工具 import 紧凑json编码
from .异常 import 后台任务错误
from .唤醒 import 输出等待者,休眠
from .模型 import 客户端作业模型
from .服务 import 客户端作业
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...后台任务.后台任务 import 任务事件,任务注册表

__all__=['包名','配置','后台任务控制器插件']

包名='@deepseek-ai/dsh-api-job-controller'
观察冲洗缺省毫秒=100#两次读取之间的合并窗口
观察最大帧缺省字节=64*1024#一帧输出的软预算

配置={
    'observeFlushMs':自然数字段(最小=1,默认值=观察冲洗缺省毫秒),
    'observeMaxFrameBytes':自然数字段(最小=1,默认值=观察最大帧缺省字节),
}

class 后台任务控制器插件(服务):
    '宿主 job 命名空间的拥有者。流是登记表的投影，不移动模型游标'
    依赖=['jobs']#作业登记表
    Config=配置#框架槽
    def __init__(自身,上下文:上下文,配置值:dict|None):
        '登记 job 服务。缺的配置键用与字段相同的默认'
        super().__init__(上下文,'jobController')
        if 配置值 is None:
            配置值={}
        if 'observeFlushMs' in 配置值 and 配置值['observeFlushMs'] is not None:
            自身._冲洗毫秒=配置值['observeFlushMs']
        else:
            自身._冲洗毫秒=观察冲洗缺省毫秒
        if 'observeMaxFrameBytes' in 配置值 and 配置值['observeMaxFrameBytes'] is not None:
            自身._最大帧字节=配置值['observeMaxFrameBytes']
        else:
            自身._最大帧字节=观察最大帧缺省字节
        def 作业变了():
            '作业名册或观察态变了就广播'
            上下文.广播('job-controller/changed')
        自身.名册=客户端作业(上下文,客户端作业模型(作业变了))#界面读的名册挂在这一份服务上

    def 列出作业(自身,请求:dict,信号:object):
        '开口交一帧整表，之后每次合并过的生命周期提交再交一帧。输出追加不刷新名册'
        等待者=输出等待者()#不丢唤醒
        def 监听(事件:任务事件):
            '输出追加不刷新。无主或属于本会话的生命周期才唤醒'
            if 事件.种类=='output':
                return
            作业=事件.任务
            拥有者=None if 作业 is None else 作业.所有者
            if 拥有者 is None or 拥有者==请求['sessionId']:
                等待者.唤醒()
        注册表:任务注册表=自身.ctx.jobs
        退订=注册表.事件.订阅({'owners':'all'},监听)#先订阅再读，中间的提交不会丢
        try:
            yield {'type':'rows','jobs':[作业.转字典() for 作业 in 注册表.列出(请求['sessionId'])]}
            while True:
                等待者.等待()
                休眠(自身._冲洗毫秒)
                yield {'type':'rows','jobs':[作业.转字典() for 作业 in 注册表.列出(请求['sessionId'])]}
        finally:#无论生成怎样停
            退订()

    def 跟随输出(自身,请求:dict,信号:object):
        '从绝对偏移交保留输出：开口锚、合并后的输出帧，终态排空后交 status 并结束'
        #调用方给了 from 就必须是非负整数。null 也算给了
        if 'from' in 请求:
            起点=请求['from']
            if not 是否整值数(起点) or 起点<0:
                raise ValueError('观察偏移非法：应为非负整数，实际为 '+紧凑json编码(起点))
        标识=str(请求['jobId'])
        等待者=输出等待者()#不丢唤醒
        移除投影=None
        def 监听(事件:任务事件):
            '只响应这一条作业。移除时记下投影，窗口过后的读取只会得到未知 id'
            nonlocal 移除投影
            if 事件.种类=='output':
                变更=事件.标识
            else:
                变更=事件.任务.标识
            if 变更!=标识:
                return
            if 事件.种类=='removed':
                移除投影=事件.任务
            等待者.唤醒()
        注册表:任务注册表=自身.ctx.jobs
        #先订阅再读。开口锚用调用方偏移，否则用环里最早的字节
        退订=注册表.事件.订阅({'owners':'all'},监听)
        try:
            会话=请求['sessionId'] if 'sessionId' in 请求 else None#无主作业不带会话
            作业=注册表.获取(标识,会话)
            if 'from' in 请求:
                游标=请求['from']
            else:
                游标=作业.输出.最早
            yield {'type':'opened','job':作业.转字典(),'from':游标}
            while True:
                #拆掉用宣布时的投影收尾
                if 移除投影 is not None:
                    yield {'type':'status','job':移除投影.转字典()}
                    return
                读=注册表.按偏移读取(标识,游标,会话)
                #按软预算切帧。单块更大也整块送出。lossy 只标第一帧
                if len(读.分块)>0 or 读.有损:
                    批次=[]
                    批次字节=0
                    标有损=bool(读.有损)
                    for 输出块 in 读.分块:
                        批次.append(输出块.转字典())
                        批次字节=批次字节+utf8字节数(输出块.文本)
                        if 批次字节>=自身._最大帧字节:
                            末块=批次[len(批次)-1]
                            结束=末块['at']+utf8字节数(末块['text'])
                            帧={'type':'output','chunks':批次,'next':结束}
                            if 标有损:
                                帧['lossy']=True
                            yield 帧
                            标有损=False
                            批次=[]
                            批次字节=0
                    if len(批次)>0 or 标有损:#尾块，或这次只有有损标记
                        帧={'type':'output','chunks':批次,'next':读.下一}
                        if 标有损:
                            帧['lossy']=True
                        yield 帧
                游标=读.下一
                作业=注册表.获取(标识,会话)
                #已结算且环已排空就交 status 并结束
                if 作业.状态名!='running' and 作业.状态名!='stopping' and 游标>=作业.输出.总量:
                    yield {'type':'status','job':作业.转字典()}
                    return
                等待者.等待()
                休眠(自身._冲洗毫秒)
        finally:#无论生成怎样停
            退订()

    def 终止作业(自身,请求:dict)->dict:
        '代人类停止一条看得见的作业。原因不是模型请求的，拥有者仍会收到完成通知'
        作业表:任务注册表=自身.ctx.jobs
        #看不见的 id 与别的会话都当成 job/not-found
        try:
            作业表.获取(请求['jobId'],请求['sessionId'])
        except Exception as 错误:
            raise 后台任务错误('job/not-found',str(错误),{'sessionId':请求['sessionId'],'jobId':请求['jobId']},错误)
        结局=作业表.终止(请求['jobId'],请求['sessionId'],'由用户取消')#同一同步段里停止
        return {'outcome':结局}

default=后台任务控制器插件
