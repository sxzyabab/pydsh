from __future__ import annotations
lazy import sys
lazy from .异常 import ssh错误
lazy from .ssh辅助 import 运行ssh辅助
lazy from .流安全 import 文件流

__all__=['入口工具']

class 入口工具:
    'SSH 辅助入口接线'

    @staticmethod
    def 主入口():
        '辅助模块拥有请求与清理；本入口只接线'
        退出码=0#失败时改成约定的 127
        def 运行失败(错误:object):
            '运行失败：写诊断并改退出码'
            nonlocal 退出码
            消息=错误.args[0] if isinstance(错误,BaseException) and len(错误.args)>0 else str(错误)
            sys.stderr.write('dsh-ssh-sandbox: '+str(消息)+'\n')
            退出码=127
        try:
            if len(sys.argv)!=1:
                raise ssh错误('SSH 助手不接受命令参数')
            已打包=getattr(sys,'frozen',False)#frozen 表示已经打包
            运行ssh辅助({
                'input':文件流(sys.stdin.buffer,关闭文件=False),#标准流归 OpenSSH，这里不关
                'output':文件流(sys.stdout.buffer,关闭文件=False),
                'entryPath':sys.executable if 已打包 else __file__,#供摘要的入口文件
                'kind':'executable' if 已打包 else 'script',
            })
        except Exception as 错误:
            运行失败(错误)
        if 退出码!=0:
            sys.exit(退出码)

if __name__=='__main__':
    入口工具.主入口()
