'换行分隔 JSON-RPC 2.0 的客户端侧端点。请求按 id 挂起为 Future，行在唯一读线程里分派，写出串行'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from json import loads as 解码
lazy from uuid import uuid4 as 生成标识
lazy from concurrent.futures import Future as 未来,TimeoutError as 未来超时
lazy from threading import Lock as 互斥锁
lazy from ...工具.线程调度 import 线程调度器#D2 读输出线程走唯一入口
lazy from .帧 import 换行帧解码器,ndjson帧工具
lazy from .消息 import jsonrpc消息工具
lazy from .异常 import 远程调用传输错误,远程调用响应错误,远程调用请求超时

__all__=['换行JSONRPC传输']

class 换行JSONRPC传输:
    '调用方的按行端点。启动挂读线程；关闭拒绝未完成请求，不销毁流'
    def __init__(自身,输入流:object,输出流:object):
        '记下入站与出站字节流'
        自身.输入=输入流
        自身.输出=输出流
        自身.行解码=换行帧解码器()
        自身.已启动=False
        自身.通知处理=None
        自身.未决={}#按请求 id 挂起的 Future
        自身.锁=互斥锁()#未决与关闭原因互斥
        自身.写锁=互斥锁()#写出串行
        自身.关闭原因=None#首次致命原因，之后的新请求直接抛出它

    def 启动(自身):
        '幂等。读线程到对端 EOF 才结束，是 D2 的读输出线程'
        if 自身.已启动:
            return
        自身.已启动=True
        线程调度器.启动线程('D2',自身._读循环,'sdk传输读取')

    def 关闭(自身):
        '在启动之前调用也安全。拒绝未完成请求与之后的新请求，不销毁流'
        自身._失败未决(远程调用传输错误('JSON-RPC 传输已关闭'))

    def 安装通知处理函数(自身,处理函数:可调用):
        '安装通知处理函数，替换先前的处理函数'
        自身.通知处理=处理函数

    def 发送请求(自身,方法:str,参数:object,超时秒:int|float|None=None)->object:
        '发送请求并阻塞到结果。对端错误响应抛远程调用响应错误，超时抛远程调用请求超时'
        with 自身.锁:
            关闭原因=自身.关闭原因
        if 关闭原因 is not None:
            raise 关闭原因
        标识='req_'+生成标识().hex#无连字符请求 id
        完成=未来()
        with 自身.锁:
            自身.未决[标识]=完成#响应线程按 id 认领
        try:
            自身._写出消息(jsonrpc消息工具.构造jsonrpc请求(标识,方法,参数))
        except (OSError,ValueError) as 错误:
            with 自身.锁:
                自身.未决.pop(标识,None)#写出失败，响应不会来
            raise 远程调用传输错误(f'JSON-RPC 写出失败：{type(错误).__name__}') from 错误
        if 超时秒 is None:
            return 完成.result()
        try:
            return 完成.result(超时秒)
        except 未来超时:
            with 自身.锁:
                自身.未决.pop(标识,None)#撤掉登记，迟到的响应按未知 id 忽略
            raise 远程调用请求超时(f'{方法} 在 {round(超时秒*1000)}ms 内没有回包')

    def _读循环(自身):
        '读到 EOF 或出错为止。对端 EOF 表示它不会再回任何包'
        while True:
            try:
                数据块=自身.输入.read(65536)
                if not 数据块:
                    break
                自身._处理数据(数据块)
            except (OSError,ValueError) as 错误:#管道关闭后 read 抛的是 ValueError
                自身._失败未决(远程调用传输错误(f'JSON-RPC 输入读取失败：{type(错误).__name__}'))
                return
        自身._失败未决(远程调用传输错误('JSON-RPC 输入已关闭'))

    def _处理数据(自身,数据块:object):
        '切出完整行并逐条分派。畸形行由分派处忽略'
        for 完整行 in (自身.行解码 << 数据块):
            自身._处理行(完整行)

    def _处理行(自身,完整行:str):
        '响应结算未决，通知交给处理函数，入站请求一律回答找不到方法'
        try:
            消息=解码(完整行)
        except ValueError:
            return#对端发出畸形行只丢这一行，不断连接
        种类=jsonrpc消息工具.分类jsonrpc消息(消息)
        if 种类=='响应':
            自身._结算响应(消息['id'],消息)
            return
        if 种类=='通知':
            处理=自身.通知处理
            if 处理 is not None:
                原始参数=消息['params'] if 'params' in 消息 else None
                if isinstance(原始参数,dict):
                    处理(消息['method'],原始参数)
                else:
                    处理(消息['method'],{})
            return
        if 种类=='请求':
            自身._写出消息(jsonrpc消息工具.构造jsonrpc错误响应(消息['id'],-32601,'找不到方法：'+str(消息['method'])))

    def _结算响应(自身,标识:object,帧:dict):
        '未知 id 忽略。错误对象原样保留 code、message 与 data'
        with 自身.锁:
            完成=自身.未决.pop(标识,None)
        if 完成 is None:
            return
        错误对象=帧['error'] if 'error' in 帧 else None
        if isinstance(错误对象,dict):
            原始码=错误对象['code'] if 'code' in 错误对象 else None
            码=原始码 if isinstance(原始码,(int,float)) and not isinstance(原始码,bool) else None
            原始消息=错误对象['message'] if 'message' in 错误对象 else None
            消息=原始消息 if isinstance(原始消息,str) else 'JSON-RPC 错误'
            完成.set_exception(远程调用响应错误(码,消息,错误对象['data'] if 'data' in 错误对象 else None))
            return
        完成.set_result(帧['result'] if 'result' in 帧 else None)

    def _写出消息(自身,消息:dict):
        '序列化后加换行写成字节。两端都是子进程的二进制管道'
        写出行=ndjson帧工具.编码ndjson行(消息).encode('utf-8')
        with 自身.写锁:
            自身.输出.write(写出行)
            自身.输出.flush()

    def _失败未决(自身,错误:object):
        '首次原因胜出，之后的新请求直接抛出同一个原因'
        with 自身.锁:
            if 自身.关闭原因 is None:
                自身.关闭原因=错误
            原因=自身.关闭原因
            完成表=list(自身.未决.values())
            自身.未决.clear()
        for 完成 in 完成表:
            完成.set_exception(原因)
