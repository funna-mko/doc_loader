#!/usr/bin/env python3
"""
Integration Test Runner for Document Parser Library.

This script runs all integration tests and generates a comprehensive report
of test results, performance metrics, and coverage analysis.
"""

import sys
import time
import subprocess
from pathlib import Path
from typing import Dict, List, Any
import json


class IntegrationTestRunner:
    """Comprehensive integration test runner."""
    
    def __init__(self):
        self.test_results = {}
        self.performance_metrics = {}
        self.start_time = None
        self.end_time = None
    
    def run_test_suite(self, test_file: str, description: str) -> Dict[str, Any]:
        """Run a specific test suite and collect results."""
        print(f"\n{'='*60}")
        print(f"Running {description}")
        print(f"Test file: {test_file}")
        print(f"{'='*60}")
        
        start_time = time.time()
        
        try:
            # Run pytest with verbose output and collect results
            result = subprocess.run([
                sys.executable, "-m", "pytest", 
                test_file,
                "-v",
                "--tb=short",
                "--durations=10",
                "--capture=no"
            ], capture_output=True, text=True, cwd=Path(__file__).parent.parent)
            
            end_time = time.time()
            duration = end_time - start_time
            
            # Parse results
            success = result.returncode == 0
            output_lines = result.stdout.split('\n')
            error_lines = result.stderr.split('\n')
            
            # Extract test counts from pytest output
            test_count = 0
            passed_count = 0
            failed_count = 0
            skipped_count = 0
            
            for line in output_lines:
                if "passed" in line and "failed" in line:
                    # Parse line like "5 passed, 2 failed in 10.5s"
                    parts = line.split()
                    for i, part in enumerate(parts):
                        if part == "passed,":
                            passed_count = int(parts[i-1])
                        elif part == "failed":
                            failed_count = int(parts[i-1])
                        elif part == "skipped":
                            skipped_count = int(parts[i-1])
                elif "passed in" in line:
                    # Parse line like "10 passed in 5.2s"
                    parts = line.split()
                    for i, part in enumerate(parts):
                        if part == "passed":
                            passed_count = int(parts[i-1])
            
            test_count = passed_count + failed_count + skipped_count
            
            return {
                "success": success,
                "duration": duration,
                "test_count": test_count,
                "passed": passed_count,
                "failed": failed_count,
                "skipped": skipped_count,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "description": description
            }
            
        except Exception as e:
            return {
                "success": False,
                "duration": time.time() - start_time,
                "error": str(e),
                "description": description
            }
    
    def run_all_integration_tests(self):
        """Run all integration test suites."""
        self.start_time = time.time()
        
        test_suites = [
            ("tests/test_e2e_integration.py", "End-to-End Integration Tests"),
            ("tests/test_performance_integration.py", "Performance Integration Tests"),
            ("tests/test_configuration_patterns.py", "Configuration Pattern Tests"),
            ("tests/test_ai_integration.py", "AI Processing Integration Tests"),
            ("tests/test_config_integration.py", "Configuration System Integration Tests"),
            ("tests/test_metadata_integration.py", "Metadata Collection Integration Tests"),
            ("tests/test_partial_results_integration.py", "Partial Results Integration Tests"),
            ("tests/test_element_correlation_integration.py", "Element Correlation Integration Tests"),
            ("tests/test_semantic_integration.py", "Semantic Processing Integration Tests"),
            ("tests/test_ocr_integration.py", "OCR Processing Integration Tests")
        ]
        
        print("Starting Comprehensive Integration Test Suite")
        print(f"Total test suites: {len(test_suites)}")
        print(f"Start time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        
        for test_file, description in test_suites:
            if Path(test_file).exists():
                result = self.run_test_suite(test_file, description)
                self.test_results[test_file] = result
            else:
                print(f"Warning: Test file {test_file} not found, skipping...")
                self.test_results[test_file] = {
                    "success": False,
                    "error": "Test file not found",
                    "description": description,
                    "skipped": True
                }
        
        self.end_time = time.time()
    
    def generate_report(self) -> str:
        """Generate comprehensive test report."""
        total_duration = self.end_time - self.start_time
        
        # Calculate overall statistics
        total_tests = 0
        total_passed = 0
        total_failed = 0
        total_skipped = 0
        successful_suites = 0
        failed_suites = 0
        
        for result in self.test_results.values():
            if result.get("skipped"):
                continue
                
            if result["success"]:
                successful_suites += 1
            else:
                failed_suites += 1
            
            total_tests += result.get("test_count", 0)
            total_passed += result.get("passed", 0)
            total_failed += result.get("failed", 0)
            total_skipped += result.get("skipped", 0)
        
        # Generate report
        report = []
        report.append("=" * 80)
        report.append("DOCUMENT PARSER LIBRARY - INTEGRATION TEST REPORT")
        report.append("=" * 80)
        report.append("")
        report.append(f"Test execution completed at: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"Total execution time: {total_duration:.2f} seconds")
        report.append("")
        
        # Overall summary
        report.append("OVERALL SUMMARY")
        report.append("-" * 40)
        report.append(f"Test Suites: {successful_suites + failed_suites} total")
        report.append(f"  ✓ Successful: {successful_suites}")
        report.append(f"  ✗ Failed: {failed_suites}")
        report.append("")
        report.append(f"Individual Tests: {total_tests} total")
        report.append(f"  ✓ Passed: {total_passed}")
        report.append(f"  ✗ Failed: {total_failed}")
        report.append(f"  ⚠ Skipped: {total_skipped}")
        report.append("")
        
        if total_tests > 0:
            success_rate = (total_passed / total_tests) * 100
            report.append(f"Success Rate: {success_rate:.1f}%")
        report.append("")
        
        # Detailed results by test suite
        report.append("DETAILED RESULTS BY TEST SUITE")
        report.append("-" * 40)
        
        for test_file, result in self.test_results.items():
            if result.get("skipped"):
                report.append(f"⚠ SKIPPED: {result['description']}")
                report.append(f"   Reason: {result.get('error', 'Unknown')}")
                continue
            
            status = "✓ PASSED" if result["success"] else "✗ FAILED"
            report.append(f"{status}: {result['description']}")
            report.append(f"   File: {test_file}")
            report.append(f"   Duration: {result['duration']:.2f}s")
            
            if result.get("test_count", 0) > 0:
                report.append(f"   Tests: {result['test_count']} total, {result.get('passed', 0)} passed, {result.get('failed', 0)} failed")
            
            if not result["success"] and result.get("stderr"):
                # Show first few lines of error
                error_lines = result["stderr"].split('\n')[:5]
                report.append("   Error preview:")
                for line in error_lines:
                    if line.strip():
                        report.append(f"     {line}")
            
            report.append("")
        
        # Performance summary
        report.append("PERFORMANCE SUMMARY")
        report.append("-" * 40)
        
        performance_suites = [r for r in self.test_results.values() 
                            if "Performance" in r.get("description", "")]
        
        if performance_suites:
            avg_duration = sum(r["duration"] for r in performance_suites) / len(performance_suites)
            report.append(f"Performance test suites: {len(performance_suites)}")
            report.append(f"Average duration: {avg_duration:.2f}s")
            
            slowest = max(performance_suites, key=lambda x: x["duration"])
            report.append(f"Slowest suite: {slowest['description']} ({slowest['duration']:.2f}s)")
        else:
            report.append("No performance test results available")
        
        report.append("")
        
        # Recommendations
        report.append("RECOMMENDATIONS")
        report.append("-" * 40)
        
        if failed_suites > 0:
            report.append("• Fix failing test suites before deployment")
            report.append("• Review error messages and stack traces")
        
        if total_failed > 0:
            report.append("• Investigate individual test failures")
            report.append("• Check for environment-specific issues")
        
        if successful_suites == len([r for r in self.test_results.values() if not r.get("skipped")]):
            report.append("• All test suites passed successfully!")
            report.append("• System is ready for deployment")
        
        # Test coverage recommendations
        report.append("• Consider adding more edge case tests")
        report.append("• Monitor performance metrics in production")
        report.append("• Update test data regularly")
        
        report.append("")
        report.append("=" * 80)
        
        return "\n".join(report)
    
    def save_detailed_results(self, output_file: str = "integration_test_results.json"):
        """Save detailed test results to JSON file."""
        detailed_results = {
            "execution_time": {
                "start": self.start_time,
                "end": self.end_time,
                "duration": self.end_time - self.start_time
            },
            "summary": {
                "total_suites": len([r for r in self.test_results.values() if not r.get("skipped")]),
                "successful_suites": len([r for r in self.test_results.values() if r.get("success")]),
                "failed_suites": len([r for r in self.test_results.values() if not r.get("success") and not r.get("skipped")]),
                "total_tests": sum(r.get("test_count", 0) for r in self.test_results.values()),
                "total_passed": sum(r.get("passed", 0) for r in self.test_results.values()),
                "total_failed": sum(r.get("failed", 0) for r in self.test_results.values()),
                "total_skipped": sum(r.get("skipped", 0) for r in self.test_results.values())
            },
            "test_results": self.test_results
        }
        
        with open(output_file, 'w') as f:
            json.dump(detailed_results, f, indent=2, default=str)
        
        print(f"Detailed results saved to: {output_file}")


def main():
    """Main function to run integration tests."""
    runner = IntegrationTestRunner()
    
    try:
        runner.run_all_integration_tests()
        
        # Generate and display report
        report = runner.generate_report()
        print("\n" + report)
        
        # Save detailed results
        runner.save_detailed_results()
        
        # Save report to file
        with open("integration_test_report.txt", "w") as f:
            f.write(report)
        print("Report saved to: integration_test_report.txt")
        
        # Exit with appropriate code
        failed_suites = len([r for r in runner.test_results.values() 
                           if not r.get("success") and not r.get("skipped")])
        
        if failed_suites > 0:
            print(f"\n❌ {failed_suites} test suite(s) failed")
            sys.exit(1)
        else:
            print("\n✅ All test suites passed successfully!")
            sys.exit(0)
            
    except KeyboardInterrupt:
        print("\n\nTest execution interrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"\n\nError running integration tests: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()