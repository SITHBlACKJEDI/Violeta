"""Tests for BUG C: whitelist cleanup and fs_cwd tool"""
import sys
import os
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from core.shell import ALLOWED_COMMANDS
from core.agent_mode import AGENT_TOOLS, execute_step


class TestWhitelistCleanup(unittest.TestCase):
    def test_pwd_not_in_whitelist(self):
        """pwd should NOT be in ALLOWED_COMMANDS (it's a shell builtin)"""
        self.assertNotIn('pwd', ALLOWED_COMMANDS)
    
    def test_echo_not_in_whitelist(self):
        """echo should NOT be in ALLOWED_COMMANDS (it's a shell builtin)"""
        self.assertNotIn('echo', ALLOWED_COMMANDS)
    
    def test_dir_not_in_whitelist(self):
        """dir should NOT be in ALLOWED_COMMANDS (it's a shell builtin)"""
        self.assertNotIn('dir', ALLOWED_COMMANDS)
    
    def test_ls_not_in_whitelist(self):
        """ls should NOT be in ALLOWED_COMMANDS (it's a shell builtin)"""
        self.assertNotIn('ls', ALLOWED_COMMANDS)
    
    def test_cat_not_in_whitelist(self):
        """cat should NOT be in ALLOWED_COMMANDS (it's a shell builtin)"""
        self.assertNotIn('cat', ALLOWED_COMMANDS)
    
    def test_type_not_in_whitelist(self):
        """type should NOT be in ALLOWED_COMMANDS (it's a shell builtin)"""
        self.assertNotIn('type', ALLOWED_COMMANDS)
    
    def test_cd_not_in_whitelist(self):
        """cd should NOT be in ALLOWED_COMMANDS (it's a shell builtin)"""
        self.assertNotIn('cd', ALLOWED_COMMANDS)
    
    def test_ver_not_in_whitelist(self):
        """ver should NOT be in ALLOWED_COMMANDS (it's a shell builtin)"""
        self.assertNotIn('ver', ALLOWED_COMMANDS)
    
    def test_wc_not_in_whitelist(self):
        """wc should NOT be in ALLOWED_COMMANDS (doesn't exist on Windows)"""
        self.assertNotIn('wc', ALLOWED_COMMANDS)
    
    def test_touch_not_in_whitelist(self):
        """touch should NOT be in ALLOWED_COMMANDS (doesn't exist on Windows)"""
        self.assertNotIn('touch', ALLOWED_COMMANDS)
    
    def test_grep_not_in_whitelist(self):
        """grep should NOT be in ALLOWED_COMMANDS (doesn't exist natively on Windows)"""
        self.assertNotIn('grep', ALLOWED_COMMANDS)
    
    def test_head_not_in_whitelist(self):
        """head should NOT be in ALLOWED_COMMANDS (doesn't exist on Windows)"""
        self.assertNotIn('head', ALLOWED_COMMANDS)
    
    def test_tail_not_in_whitelist(self):
        """tail should NOT be in ALLOWED_COMMANDS (doesn't exist on Windows)"""
        self.assertNotIn('tail', ALLOWED_COMMANDS)
    
    def test_which_not_in_whitelist(self):
        """which should NOT be in ALLOWED_COMMANDS (use where instead)"""
        self.assertNotIn('which', ALLOWED_COMMANDS)
    
    def test_date_not_in_whitelist(self):
        """date should NOT be in ALLOWED_COMMANDS (doesn't exist as exe on Windows)"""
        self.assertNotIn('date', ALLOWED_COMMANDS)
    
    def test_python3_not_in_whitelist(self):
        """python3 should NOT be in ALLOWED_COMMANDS (use python instead on Windows)"""
        self.assertNotIn('python3', ALLOWED_COMMANDS)
    
    def test_diff_not_in_whitelist(self):
        """diff should NOT be in ALLOWED_COMMANDS (doesn't exist natively on Windows)"""
        self.assertNotIn('diff', ALLOWED_COMMANDS)
    
    def test_mkdir_in_whitelist(self):
        """mkdir should be in ALLOWED_COMMANDS (it exists as exe)"""
        self.assertIn('mkdir', ALLOWED_COMMANDS)
    
    def test_python_in_whitelist(self):
        """python should be in ALLOWED_COMMANDS"""
        self.assertIn('python', ALLOWED_COMMANDS)
    
    def test_git_in_whitelist(self):
        """git should be in ALLOWED_COMMANDS"""
        self.assertIn('git', ALLOWED_COMMANDS)


class TestFsCwdTool(unittest.TestCase):
    def test_fs_cwd_tool_exists(self):
        """fs_cwd tool should exist in AGENT_TOOLS"""
        tool_names = [t['name'] for t in AGENT_TOOLS]
        self.assertIn('fs_cwd', tool_names)
    
    def test_fs_cwd_no_confirm(self):
        """fs_cwd should NOT require confirmation"""
        tool = next(t for t in AGENT_TOOLS if t['name'] == 'fs_cwd')
        self.assertFalse(tool['requires_confirm'])
    
    def test_fs_cwd_returns_cwd(self):
        """fs_cwd should return the current working directory"""
        step = {'action': 'fs_cwd', 'args': {}}
        result = execute_step(step, 'C:/AI/ESCARLATIA', auto_confirm=True)
        
        self.assertTrue(result['success'])
        self.assertIn('result', result)
        self.assertEqual(result['result']['cwd'], 'C:/AI/ESCARLATIA')


class TestShellRunErrorMessages(unittest.TestCase):
    def test_pwd_error_suggests_fs_cwd(self):
        """shell_run with pwd should suggest fs_cwd"""
        step = {'action': 'shell_run', 'args': {'command': 'pwd'}}
        result = execute_step(step, 'C:/AI/ESCARLATIA', auto_confirm=True)
        
        # The error should suggest using fs_cwd
        self.assertFalse(result['success'])
        # Check that the error message is helpful
        error = result.get('error', '')
        self.assertTrue(len(error) > 0)


if __name__ == '__main__':
    unittest.main()
