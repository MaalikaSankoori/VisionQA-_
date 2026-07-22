// ============================================================
// VERSION 2 ELEMENT REFERENCES
// ============================================================

const searchInput =
    document.querySelector(
        ".catalog-query-control"
    );


const searchButton =
    document.querySelector(
        ".catalog-search-action"
    );


const resultsSection =
    document.querySelector(
        ".catalog-output-area"
    );


const productResults =
    document.querySelector(
        ".catalog-items-grid"
    );


// ============================================================
// PRODUCT DATA
// ============================================================

const products = [

    {
        name:
            "Wireless Headphones",

        description:
            "Premium wireless headphones with noise cancellation.",

        price:
            "₹4,999"
    },


    {
        name:
            "Wireless Headphones Pro",

        description:
            "High-quality headphones with immersive surround sound.",

        price:
            "₹7,999"
    },


    {
        name:
            "Bluetooth Speaker",

        description:
            "Portable Bluetooth speaker with powerful audio.",

        price:
            "₹2,499"
    },


    {
        name:
            "Smart Watch",

        description:
            "Fitness tracking and smart notifications on your wrist.",

        price:
            "₹5,999"
    }

];


// ============================================================
// SEARCH FUNCTION
// ============================================================

function searchProducts() {

    const searchTerm =
        searchInput
            .value
            .trim()
            .toLowerCase();


    productResults.innerHTML =
        "";


    const matchingProducts =
        products.filter(

            product =>

                product
                    .name
                    .toLowerCase()
                    .includes(
                        searchTerm
                    )

        );


    // ========================================================
    // NO RESULTS
    // ========================================================

    if (
        matchingProducts.length === 0
    ) {

        productResults.innerHTML =
            `
            <article class="new-product-card">

                <h3>
                    No products found
                </h3>

                <p>
                    Try searching for another product.
                </p>

            </article>
            `;

    }


    // ========================================================
    // MATCHING PRODUCTS
    // ========================================================

    else {

        matchingProducts.forEach(

            product => {

                const productCard =
                    document.createElement(
                        "article"
                    );


                productCard.className =
                    "new-product-card";


                productCard.innerHTML =
                    `

                    <div class="product-icon">

                        🎧

                    </div>


                    <div class="product-information">

                        <h3>

                            ${product.name}

                        </h3>


                        <p>

                            ${product.description}

                        </p>


                        <div class="product-bottom-row">

                            <span class="new-price">

                                ${product.price}

                            </span>


                            <span class="availability">

                                In Stock

                            </span>

                        </div>

                    </div>

                    `;


                productResults.appendChild(
                    productCard
                );

            }

        );

    }


    // ========================================================
    // DISPLAY RESULTS
    // ========================================================

    resultsSection
        .classList
        .remove(
            "is-hidden"
        );

}


// ============================================================
// MOUSE CLICK
// ============================================================

searchButton.addEventListener(

    "click",

    searchProducts

);


// ============================================================
// KEYBOARD ACCESS FOR CUSTOM BUTTON
// ============================================================

searchButton.addEventListener(

    "keydown",

    function (
        event
    ) {

        if (
            event.key === "Enter"
            ||
            event.key === " "
        ) {

            event.preventDefault();

            searchProducts();

        }

    }

);


// ============================================================
// ENTER KEY FROM SEARCH INPUT
// ============================================================

searchInput.addEventListener(

    "keydown",

    function (
        event
    ) {

        if (
            event.key ===
            "Enter"
        ) {

            searchProducts();

        }

    }

);