import os
import requests
from dotenv import load_dotenv


load_dotenv()


def get_uground_api_url():

    api_url = os.getenv(
        "UGROUND_API_URL"
    )

    if not api_url:

        raise ValueError(
            "UGROUND_API_URL was not found in the .env file."
        )

    return api_url.rstrip("/")


def ground_element(
    screenshot_path,
    target,
    timeout=120
):

    api_url = get_uground_api_url()

    endpoint = (
        f"{api_url}/ground"
    )

    print(
        "\nSending target to UGround..."
    )

    print(
        "Target:",
        target
    )

    print(
        "Screenshot:",
        screenshot_path
    )

    print(
        "UGround endpoint:",
        endpoint
    )


    try:

        with open(
            screenshot_path,
            "rb"
        ) as image_file:

            response = requests.post(

                endpoint,

                files={
                    "image": (
                        os.path.basename(
                            screenshot_path
                        ),
                        image_file,
                        "image/png"
                    )
                },

                data={
                    "target":
                        target
                },

                timeout=
                    timeout
            )


        # ----------------------------------------------------
        # PRINT HTTP RESPONSE INFORMATION
        # ----------------------------------------------------

        print(
            "\nUGround HTTP status:",
            response.status_code
        )


        # ----------------------------------------------------
        # HANDLE NON-SUCCESS HTTP RESPONSE
        # ----------------------------------------------------

        if not response.ok:

            print(
                "UGround API error response:"
            )

            print(
                response.text
            )

            return {

                "success":
                    False,

                "error":
                    (
                        f"UGround API returned HTTP "
                        f"{response.status_code}: "
                        f"{response.text}"
                    )
            }


        # ----------------------------------------------------
        # PARSE JSON RESPONSE
        # ----------------------------------------------------

        try:

            result = (
                response.json()
            )

        except ValueError:

            print(
                "UGround returned invalid JSON:"
            )

            print(
                response.text
            )

            return {

                "success":
                    False,

                "error":
                    (
                        "UGround API returned a response "
                        "that was not valid JSON."
                    ),

                "raw_response":
                    response.text
            }


        # ----------------------------------------------------
        # CHECK INFERENCE RESULT
        # ----------------------------------------------------

        if not result.get(
            "success",
            False
        ):

            error_message = (
                result.get(
                    "error",
                    "UGround inference failed."
                )
            )

            print(
                "\nUGround inference failed:"
            )

            print(
                error_message
            )

            if result.get(
                "raw_output"
            ):

                print(
                    "Raw model output:",
                    result[
                        "raw_output"
                    ]
                )


            return {

                "success":
                    False,

                "error":
                    error_message,

                "raw_output":
                    result.get(
                        "raw_output"
                    )
            }


        # ----------------------------------------------------
        # SUCCESS
        # ----------------------------------------------------

        print(
            "\n✓ UGround prediction received"
        )


        print(

            "Normalized coordinates:",

            (
                result[
                    "normalized_x"
                ],

                result[
                    "normalized_y"
                ]
            )
        )


        print(

            "Pixel coordinates:",

            (
                round(
                    result[
                        "pixel_x"
                    ],
                    2
                ),

                round(
                    result[
                        "pixel_y"
                    ],
                    2
                )
            )
        )


        return result


    # --------------------------------------------------------
    # TIMEOUT
    # --------------------------------------------------------

    except requests.exceptions.Timeout as error:

        print(
            "\n❌ UGround request timed out."
        )

        print(
            "Details:",
            str(error)
        )


        return {

            "success":
                False,

            "error":
                (
                    "UGround API request timed out. "
                    f"Details: {error}"
                )
        }


    # --------------------------------------------------------
    # CONNECTION FAILURE
    # --------------------------------------------------------

    except requests.exceptions.ConnectionError as error:

        print(
            "\n❌ Could not connect to UGround API."
        )

        print(
            "Endpoint:",
            endpoint
        )

        print(
            "Details:",
            str(error)
        )


        return {

            "success":
                False,

            "error":
                (
                    "Could not connect to the UGround API. "
                    "Check that the Colab runtime and ngrok "
                    "tunnel are still running. "
                    f"Details: {error}"
                )
        }


    # --------------------------------------------------------
    # OTHER HTTP ERRORS
    # --------------------------------------------------------

    except requests.exceptions.RequestException as error:

        print(
            "\n❌ UGround HTTP request failed."
        )

        print(
            "Details:",
            str(error)
        )


        return {

            "success":
                False,

            "error":
                str(error)
        }


    # --------------------------------------------------------
    # UNEXPECTED ERROR
    # --------------------------------------------------------

    except Exception as error:

        print(
            "\n❌ Unexpected UGround client error."
        )

        print(
            "Error type:",
            type(
                error
            ).__name__
        )

        print(
            "Details:",
            str(error)
        )


        return {

            "success":
                False,

            "error":
                (
                    f"{type(error).__name__}: "
                    f"{error}"
                )
        }