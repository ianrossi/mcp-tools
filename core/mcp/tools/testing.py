"""
Testing MCP Tools
Provides test execution, coverage analysis, linting, and quality checks
"""
import os
import logging
import subprocess
from typing import Optional, List, Dict, Any
from pathlib import Path
import json

logger = logging.getLogger(__name__)


async def run_tests_impl(
    test_path: Optional[str] = None,
    test_pattern: Optional[str] = None,
    verbose: bool = False,
    coverage: bool = False
) -> str:
    """
    Run tests using pytest.
    
    Args:
        test_path: Path to test file or directory (defaults to 'tests/')
        test_pattern: Test name pattern to match (e.g., "test_auth*")
        verbose: Verbose output
        coverage: Collect coverage data
    
    Returns:
        Test results
    
    Example:
        run_tests(
            test_path="tests/test_auth.py",
            verbose=True,
            coverage=True
        )
    """
    try:
        # Build pytest command
        cmd = ["pytest"]
        
        if verbose:
            cmd.append("-v")
        
        if coverage:
            cmd.extend(["--cov=core", "--cov-report=term-missing"])
        
        if test_pattern:
            cmd.extend(["-k", test_pattern])
        
        if test_path:
            cmd.append(test_path)
        else:
            cmd.append("tests/")
        
        # Run tests
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=Path.cwd(),
            timeout=300  # 5 minute timeout
        )
        
        output = result.stdout + result.stderr
        
        # Parse result
        if result.returncode == 0:
            status = "✅ PASSED"
        elif result.returncode == 1:
            status = "❌ FAILED"
        else:
            status = f"⚠️ ERROR (code {result.returncode})"
        
        return f"""## Test Results: {status}

```
{output}
```
"""
    
    except subprocess.TimeoutExpired:
        return "❌ Tests timed out (>5 minutes)"
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to run tests: {e.stderr}")
        return f"❌ Failed to run tests: {e.stderr}"
    except Exception as e:
        logger.error(f"Failed to run tests: {e}")
        return f"❌ Error running tests: {str(e)}"


async def get_coverage_report_impl(
    source_dir: str = "core",
    report_format: str = "term"
) -> str:
    """
    Generate test coverage report.
    
    Args:
        source_dir: Source code directory to measure coverage
        report_format: Report format ('term', 'html', 'json', 'xml')
    
    Returns:
        Coverage report
    
    Example:
        get_coverage_report(
            source_dir="core",
            report_format="term"
        )
    """
    try:
        # Run tests with coverage
        cmd = [
            "pytest",
            "--cov=" + source_dir,
            f"--cov-report={report_format}",
            "--cov-report=term-missing",
            "tests/"
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=Path.cwd(),
            timeout=300
        )
        
        output = result.stdout + result.stderr
        
        return f"""## Coverage Report

```
{output}
```
"""
    
    except subprocess.TimeoutExpired:
        return "❌ Coverage report timed out (>5 minutes)"
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to generate coverage: {e.stderr}")
        return f"❌ Failed to generate coverage: {e.stderr}"
    except Exception as e:
        logger.error(f"Failed to generate coverage: {e}")
        return f"❌ Error generating coverage: {str(e)}"


async def run_linter_impl(
    files: Optional[List[str]] = None,
    linter: str = "ruff",
    fix: bool = False
) -> str:
    """
    Run linter on Python code.
    
    Args:
        files: Specific files to lint (defaults to all Python files)
        linter: Linter to use ('ruff', 'flake8', 'pylint')
        fix: Auto-fix issues (ruff only)
    
    Returns:
        Linter results
    
    Example:
        run_linter(
            files=["core/auth.py"],
            linter="ruff",
            fix=True
        )
    """
    try:
        if linter == "ruff":
            cmd = ["ruff", "check"]
            if fix:
                cmd.append("--fix")
            if files:
                cmd.extend(files)
            else:
                cmd.append(".")
        
        elif linter == "flake8":
            cmd = ["flake8"]
            if files:
                cmd.extend(files)
            else:
                cmd.append(".")
        
        elif linter == "pylint":
            cmd = ["pylint"]
            if files:
                cmd.extend(files)
            else:
                cmd.extend(["core", "tests"])
        
        else:
            return f"❌ Unknown linter: {linter}"
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=Path.cwd(),
            timeout=120
        )
        
        output = result.stdout + result.stderr
        
        if result.returncode == 0:
            status = "✅ No issues found"
        else:
            status = f"⚠️ {result.returncode} issue(s) found"
        
        return f"""## Linter Results ({linter}): {status}

```
{output if output else '(no output)'}
```
"""
    
    except subprocess.TimeoutExpired:
        return f"❌ {linter} timed out (>2 minutes)"
    except FileNotFoundError:
        return f"❌ {linter} not found. Install it first: pip install {linter}"
    except subprocess.CalledProcessError as e:
        logger.error(f"Linter failed: {e.stderr}")
        return f"❌ Linter failed: {e.stderr}"
    except Exception as e:
        logger.error(f"Failed to run linter: {e}")
        return f"❌ Error running linter: {str(e)}"


async def run_type_checker_impl(
    files: Optional[List[str]] = None,
    checker: str = "mypy"
) -> str:
    """
    Run type checker on Python code.
    
    Args:
        files: Specific files to check (defaults to all Python files)
        checker: Type checker to use ('mypy', 'pyright')
    
    Returns:
        Type checking results
    
    Example:
        run_type_checker(
            files=["core/auth.py"],
            checker="mypy"
        )
    """
    try:
        if checker == "mypy":
            cmd = ["mypy"]
            if files:
                cmd.extend(files)
            else:
                cmd.extend(["core", "tests"])
        
        elif checker == "pyright":
            cmd = ["pyright"]
            if files:
                cmd.extend(files)
            else:
                cmd.append(".")
        
        else:
            return f"❌ Unknown type checker: {checker}"
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=Path.cwd(),
            timeout=120
        )
        
        output = result.stdout + result.stderr
        
        if result.returncode == 0:
            status = "✅ No type errors"
        else:
            status = "❌ Type errors found"
        
        return f"""## Type Checking Results ({checker}): {status}

```
{output if output else '(no output)'}
```
"""
    
    except subprocess.TimeoutExpired:
        return f"❌ {checker} timed out (>2 minutes)"
    except FileNotFoundError:
        return f"❌ {checker} not found. Install it first: pip install {checker}"
    except subprocess.CalledProcessError as e:
        logger.error(f"Type checker failed: {e.stderr}")
        return f"❌ Type checker failed: {e.stderr}"
    except Exception as e:
        logger.error(f"Failed to run type checker: {e}")
        return f"❌ Error running type checker: {str(e)}"


async def analyze_test_results_impl(
    test_output: str
) -> str:
    """
    Analyze test output and provide summary.
    
    Args:
        test_output: Raw test output from pytest
    
    Returns:
        Analyzed test results with summary
    
    Example:
        analyze_test_results(
            test_output=<pytest output>
        )
    """
    try:
        lines = test_output.split('\n')
        
        # Extract key metrics
        passed = 0
        failed = 0
        errors = 0
        skipped = 0
        duration = "Unknown"
        
        for line in lines:
            if " passed" in line:
                # Parse: "10 passed in 2.5s"
                parts = line.split()
                for i, part in enumerate(parts):
                    if part == "passed":
                        passed = int(parts[i-1])
                    elif part == "failed":
                        failed = int(parts[i-1])
                    elif part == "error" or part == "errors":
                        errors = int(parts[i-1])
                    elif part == "skipped":
                        skipped = int(parts[i-1])
                    elif part.startswith("in "):
                        duration = parts[i+1]
        
        total = passed + failed + errors + skipped
        pass_rate = (passed / total * 100) if total > 0 else 0
        
        # Determine overall status
        if failed == 0 and errors == 0:
            status = "✅ ALL TESTS PASSED"
        elif failed > 0:
            status = f"❌ {failed} TEST(S) FAILED"
        else:
            status = f"⚠️ {errors} ERROR(S)"
        
        return f"""## Test Analysis: {status}

**Summary**:
- Total Tests: {total}
- Passed: {passed} ✅
- Failed: {failed} ❌
- Errors: {errors} ⚠️
- Skipped: {skipped} ⏭️
- Pass Rate: {pass_rate:.1f}%
- Duration: {duration}

**Recommendation**:
{'All tests passed! Ready for deployment.' if status.startswith('✅') else 'Fix failing tests before deployment.'}
"""
    
    except Exception as e:
        logger.error(f"Failed to analyze test results: {e}")
        return f"❌ Error analyzing test results: {str(e)}"
