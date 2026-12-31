'把一个网址交给操作系统的默认浏览器'
from __future__ import annotations
lazy import os,re,subprocess,sys
lazy from ...子进程.子进程 import 父环境工具
lazy from .异常 import 网页错误

__all__=['浏览器工具']


class 浏览器工具:
    '把网址交给默认浏览器。生产路径不改类属性，测试替换 启动器'
    启动器=subprocess.Popen

    @staticmethod
    def 打开(网址:str):
        '交给操作系统的默认浏览器，父环境先擦掉 Harness 凭据'
        #Windows。认证网址带 ?token，必须放进单引号，避免被当成 Where-Object
        if os.name=='nt':
            引用=网址.replace("'","''")#PowerShell 单引号转义
            命令=['powershell','-NoProfile','-Command',"Start-Process -FilePath '"+引用+"'"]
        elif sys.platform=='darwin':
            命令=['open',网址]
        else:
            命令=['xdg-open',网址]
        #argv 派生，不接标准输入，标准错误收回来
        启动器=浏览器工具.启动器(
            命令,
            env=父环境工具.擦洗父环境(),
            stdin=subprocess.DEVNULL,
            stdout=None,#标准输出继承
            stderr=subprocess.PIPE,
            shell=False,
            text=True,
            encoding='utf-8',#与 Node 的 utf8 一致
            errors='replace',
        )
        忽略输出,标准错误=启动器.communicate()
        码=启动器.returncode
        if 标准错误 is None:
            标准错误=''
        #非零退出变成网页错误；成功时把标准错误写回
        if 码!=0:
            去空白=标准错误.strip()
            if 去空白=='':
                原因='浏览器启动器以代码 '+str(码)+' 退出'
            else:
                首行=re.split(r'\r?\n',去空白)[0]
                原因=re.sub(r'^(?:[A-Za-z]*Error):\s*','',首行)#去掉错误类型前缀
            raise 网页错误(原因)
        if 标准错误!='':
            sys.stderr.write(标准错误)
