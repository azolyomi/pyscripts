"""
Setup:
1. Install UV
2. uv venv
3. uv pip install boto3 python-dotenv
4. make a .ENV with these keys:


Requires: boto3, python-dotenv

AWS_ACCESS_KEY_ID=''
AWS_SECRET_ACCESS_KEY=''
AWS_REGION='us-west-2'
MINECRAFT_INSTANCE_ID='i-xxxxxxxxxxxxxxxxx'

"""

import boto3
import sys
import os
from dotenv import load_dotenv

# Load environment variables from the .env file
load_dotenv()

# --- Configuration (Read from environment variables) ---
# Use constants (ALL_CAPS) for variables read from config
MINECRAFT_INSTANCE_ID = os.environ.get("MINECRAFT_INSTANCE_ID")
AWS_REGION = os.environ.get("AWS_REGION")

if not MINECRAFT_INSTANCE_ID:
    print("❌ Error: MINECRAFT_INSTANCE_ID not found in environment or .env file.")
    sys.exit(1)
if not AWS_REGION:
    print("❌ Error: AWS_REGION not found in environment or .env file.")
    sys.exit(1)


def start_ec2_instance(instance_id: str, region_name: str) -> None:
    """
    Starts an EC2 instance given its ID and AWS region.
    """
    try:
        # Boto3 automatically uses environment variables for credentials
        ec2_client = boto3.client("ec2", region_name=region_name)

        print(
            f"✅ Attempting to start instance: {instance_id} in region: {region_name}..."
        )

        # Get the current status of the instance
        response = ec2_client.describe_instances(InstanceIds=[instance_id])
        reservations = response.get("Reservations", [])

        if not reservations or not reservations[0].get("Instances"):
            print(f"❌ Error: Instance ID {instance_id} not found.")
            return

        current_state = reservations[0]["Instances"][0]["State"]["Name"]
        print(f"Current state is: **{current_state}**")

        if current_state == "running":
            print(f"👍 Instance {instance_id} is already running. No action needed.")
            return
        elif current_state == "stopped":
            # Start the instance
            ec2_client.start_instances(InstanceIds=[instance_id])
            print(
                f"🚀 Successfully requested to START instance {instance_id}. Waiting for it to enter 'running' state..."
            )

            # Wait for the instance to be running
            waiter = ec2_client.get_waiter("instance_running")
            waiter.wait(InstanceIds=[instance_id])
            print(
                f"✅ Instance {instance_id} is now **running**! Your Minecraft server should be starting up."
            )
        elif current_state == "pending":
            print(
                f"⏳ Instance {instance_id} is already pending (starting). Waiting for it to enter 'running' state..."
            )
            waiter = ec2_client.get_waiter("instance_running")
            waiter.wait(InstanceIds=[instance_id])
            print(f"✅ Instance {instance_id} is now **running**!")
        else:
            print(
                f"⚠️ Instance {instance_id} is in state: {current_state}. Cannot start from this state."
            )

    except Exception as e:
        print("--- 🛑 An error occurred ---")
        print(f"Error: {e}")
        # A more specific error check for common Boto3 issues
        if "UnauthorizedOperation" in str(e):
            print("\n💡 **Troubleshooting Tip:** Check your IAM user/role permissions.")
        elif "InvalidInstanceID" in str(e):
            print(
                f"\n💡 **Troubleshooting Tip:** Double-check that '{instance_id}' is the correct Instance ID and is in the region '{region_name}'."
            )
        sys.exit(1)


if __name__ == "__main__":
    start_ec2_instance(MINECRAFT_INSTANCE_ID, AWS_REGION)
