#!/usr/bin/env python3
"""
Generate the final comprehensive hackathon report
Simple wrapper script for easy execution
"""
import subprocess
import sys
import os

def main():
    print("🚀 Generating Final Hackathon Report...")
    print("=" * 50)
    
    # Check if comprehensive report generator exists
    if not os.path.exists("create_comprehensive_report.py"):
        print("❌ Comprehensive report generator not found!")
        return False
    
    # Run the comprehensive report generator
    try:
        result = subprocess.run([sys.executable, "create_comprehensive_report.py"], 
                              capture_output=True, text=True, check=True)
        
        print(result.stdout)
        
        # Check if report was created
        reports_dir = "reports"
        if os.path.exists(reports_dir):
            pdf_files = [f for f in os.listdir(reports_dir) if f.endswith('.pdf')]
            if pdf_files:
                latest_report = max(pdf_files, key=lambda x: os.path.getctime(os.path.join(reports_dir, x)))
                report_path = os.path.join(reports_dir, latest_report)
                file_size = os.path.getsize(report_path) / (1024 * 1024)
                
                print(f"\n📄 Final Report Details:")
                print(f"   📁 File: {latest_report}")
                print(f"   📏 Size: {file_size:.1f} MB")
                print(f"   📍 Path: {report_path}")
                print(f"\n🎯 Report Status: READY FOR HACKATHON SUBMISSION!")
                return True
        
        print("❌ No PDF report found after generation!")
        return False
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Error generating report: {e}")
        print(f"   stdout: {e.stdout}")
        print(f"   stderr: {e.stderr}")
        return False

if __name__ == "__main__":
    success = main()
    
    if success:
        print("\n" + "=" * 50)
        print("🏆 SUCCESS: Hackathon report ready!")
        print("🎯 Your comprehensive analysis is complete!")
    else:
        print("\n" + "=" * 50)
        print("❌ FAILED: Report generation unsuccessful!")
    
    sys.exit(0 if success else 1)