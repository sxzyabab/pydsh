from __future__ import annotations
lazy import json,sys,time,signal
lazy from .命令行 import 模拟LLM命令用法,解析模拟LLM命令参数,命令帮助
lazy from .服务器 import 启动模拟LLM服务器

__all__=['主入口']#仅中文公开名

def 主入口(参数向量:list|None=None):
    '解析 CLI 并启动或打印帮助'
    #没给参数向量时用去掉程序名后的 argv
    if 参数向量 is None:
        参数向量=sys.argv[1:]
    try:
        解析=解析模拟LLM命令参数(参数向量)
        if isinstance(解析,命令帮助):
            sys.stdout.write(模拟LLM命令用法)
            return
        #先不可用就先宣布再等待，然后才启动监听
        服务器选项=解析.服务器
        监听延迟=解析.监听延迟毫秒
        先不可用=解析.先不可用
        主机=服务器选项.get('host') or '127.0.0.1'
        端口=服务器选项.get('port') if 'port' in 服务器选项 else 8000
        if 先不可用:
            sys.stdout.write(json.dumps({
                'type':'unavailable',
                'baseURL':f'http://{主机}:{端口}/v1',
                'listenDelayMs':监听延迟,
            },ensure_ascii=False)+'\n')
            time.sleep(监听延迟/1000)
        def 写事件(事件:dict):
            '把遥测写成 JSONL'
            sys.stdout.write(json.dumps(事件,ensure_ascii=False)+'\n')
            sys.stdout.flush()
        服务器=启动模拟LLM服务器({**服务器选项,'onEvent':写事件})
        sys.stdout.write(json.dumps({
            'type':'ready',
            'baseURL':f"{服务器['baseURL']}/v1",
            'randomSeed':服务器['randomSeed'],
        },ensure_ascii=False)+'\n')
        sys.stdout.flush()
        #守住进程；Ctrl-C 用 130 退出，SIGTERM 用 143 退出
        关闭中=False
        def 关闭(码:int):
            '幂等关闭服务器后退出'
            nonlocal 关闭中
            if 关闭中:
                return
            关闭中=True
            服务器['close']()
            raise SystemExit(码)
        signal.signal(signal.SIGINT,lambda *_:关闭(130))
        if hasattr(signal,'SIGTERM'):
            signal.signal(signal.SIGTERM,lambda *_:关闭(143))
        while not 关闭中:
            time.sleep(0.5)
    except Exception as 错误:
        #解析或启动失败时把用法写到标准错误，再以码 1 退出
        消息=错误.args[0] if 错误.args else str(错误)
        sys.stderr.write(f'{消息}\n\n{模拟LLM命令用法}')
        raise SystemExit(1)

if __name__=='__main__':#脚本入口
    主入口()
