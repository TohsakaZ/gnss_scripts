#-*- coding:utf-8 -*-
import logging
import time
import unittest
import subprocess as sub


logger = logging.getLogger("main.run")


def run(cmd,logfile ="",timeout=24*60*60,repeat_Maxiter=1,log_info=False,ipnode=""):
    ### test
    if logfile:
        cmd = cmd + " > "+logfile
    if ipnode:
        cmd = f"srun {cmd}"

    #print("begin carry on ",cmd)
    logger_func = logger.debug
    if log_info:
        logger_func = logger.info

    logger_func("begin carry on "+cmd)

    time_beg = time.time()

    ### Repeat Only when timeout(May be network or cycle 
    for i  in range(1,repeat_Maxiter+1):
        try:
            res = sub.Popen(cmd, shell=True, stdout=sub.PIPE, stderr=sub.PIPE)
            runing_result = res.wait(timeout = timeout)
            break
        except sub.TimeoutExpired as e:
            res.kill()
            if  i < repeat_Maxiter:
                logger.warning(f"Time Out!! {i} Repeat Carry on "+cmd)
                continue
            logger.warning(e,"Time Out! " + cmd)
            raise TimeoutError(f"Time out!! command is {cmd}")
    
    if runing_result !=0:
        wrong_info = "Run wrong in cmd: "+cmd+"\n"
        wrong_info += "DETAIL INFORMATION" + 30*"="+"\n"
        wrong_info += "CMD STDERR CONTEXT:\n" 
        wrong_info+= (res.stderr.read()).decode(errors="ignore")+"\n"
        wrong_info += "CMD STDOUT CONTEXT:\n" 
        wrong_info += (res.stdout.read()).decode(errors="ignore")+"\n"
        wrong_info += "DETAIL INFORMATION" + 30*"="+"\n"
        raise RuntimeError(wrong_info)

    time_end = time.time()


    logger_func("finish! Totally spends {time:.3f} s".format(time=time_end-time_beg))

class TestRunMethod(unittest.TestCase):
    
    def test_info(self):
        with self.assertLogs('utils',logging.DEBUG) as cm:
            run("echo 'hello world'",log_info=True)
        self.assertEqual(cm.output[0],"INFO:utils:begin carry on echo 'hello world'")

    def test_debug(self):
        with self.assertLogs('utils',logging.DEBUG) as cm:
            run("echo 'hello world'")
        self.assertEqual(cm.output[0],"DEBUG:utils:begin carry on echo 'hello world'")
    
    def test_error(self):
        with self.assertLogs('utils',logging.ERROR) as cm:
            try:
                run("echo 'hello world!")
            except Exception:
                logger.error("",exc_info=True,stack_info=True)
        self.assertEqual(cm.output[0][:12],'ERROR:utils:')
        self.assertEqual(cm.output[0].count("DETAIL INFORMATION"+30*"=") , 2)

def test():
    try:
        run("xxx")
    except Exception as e:
        logger.exception("")
        raise e

if __name__ == "__main__":
    test()
    #unittest.main()
   
